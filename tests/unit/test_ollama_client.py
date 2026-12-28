import base64
import json
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import httpx
import pytest

from studio.ai.config import OllamaSettings, RuntimeSettings
from studio.ai.ollama_client import (
    GenerationResult,
    OllamaClient,
    OllamaConnectionError,
    OllamaHTTPError,
    OllamaInputError,
    OllamaResponseError,
    OllamaTimeoutError,
)


def _response(
    request: httpx.Request, payload: object, status: int = 200
) -> httpx.Response:
    return httpx.Response(status, json=payload, request=request)


def _client(
    handler: httpx.MockTransport,
    *,
    settings: OllamaSettings | None = None,
    runtime: RuntimeSettings | None = None,
    sleeps: list[float] | None = None,
) -> OllamaClient:
    sleep_calls = sleeps if sleeps is not None else []
    return OllamaClient(
        settings or OllamaSettings(retry_delay_seconds=0),
        runtime,
        transport=handler,
        sleep=sleep_calls.append,
    )


def test_lists_installed_model_metadata() -> None:
    def handle(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/api/tags"
        return _response(
            request,
            {
                "models": [
                    {
                        "name": "qwen2.5-coder:7b",
                        "model": "qwen2.5-coder:7b",
                        "size": 1234,
                        "digest": "abc",
                        "modified_at": "today",
                    }
                ]
            },
        )

    with _client(httpx.MockTransport(handle)) as client:
        models = client.list_models()

    assert models[0].name == "qwen2.5-coder:7b"
    assert models[0].size_bytes == 1234
    assert models[0].digest == "abc"


def test_text_generation_uses_local_generate_api_and_json_format() -> None:
    requests: list[dict[str, object]] = []

    def handle(request: httpx.Request) -> httpx.Response:
        requests.append(json.loads(request.content))
        return _response(
            request,
            {"model": "coder:latest", "response": '{"ok":true}', "done": True},
        )

    with _client(httpx.MockTransport(handle)) as client:
        result = client.generate_text(
            "coder:latest",
            "You are precise.",
            "Return JSON.",
            temperature=0,
            max_output_tokens=32,
            response_format="json",
        )

    assert result == GenerationResult("coder:latest", '{"ok":true}', True)
    assert requests[0]["stream"] is False
    assert requests[0]["system"] == "You are precise."
    assert requests[0]["format"] == "json"
    assert requests[0]["options"] == {"temperature": 0, "num_predict": 32}


def test_vision_generation_encodes_local_image_and_unloads_when_configured(
    tmp_path: Path,
) -> None:
    image = tmp_path / "square.png"
    image.write_bytes(b"png test data")
    requests: list[dict[str, object]] = []

    def handle(request: httpx.Request) -> httpx.Response:
        requests.append(json.loads(request.content))
        return _response(
            request, {"model": "vision:latest", "response": "red square", "done": True}
        )

    runtime = RuntimeSettings(unload_after_request=True)
    with _client(httpx.MockTransport(handle), runtime=runtime) as client:
        result = client.generate_vision(
            "vision:latest", "Describe the image.", [image], max_output_tokens=10
        )

    request = requests[0]
    assert result.response == "red square"
    assert request["images"] == [base64.b64encode(b"png test data").decode("ascii")]
    assert request["keep_alive"] == 0


def test_default_runtime_serializes_generation_requests() -> None:
    active_requests = 0
    maximum_active_requests = 0
    state_lock = threading.Lock()

    def handle(request: httpx.Request) -> httpx.Response:
        nonlocal active_requests, maximum_active_requests
        with state_lock:
            active_requests += 1
            maximum_active_requests = max(maximum_active_requests, active_requests)
        time.sleep(0.02)
        with state_lock:
            active_requests -= 1
        return _response(
            request, {"model": "coder:latest", "response": "ok", "done": True}
        )

    client = _client(httpx.MockTransport(handle))
    start_barrier = threading.Barrier(2)

    def generate(_: int) -> object:
        start_barrier.wait(timeout=1)
        return client.generate_text("coder:latest", "System.", "Prompt.")

    try:
        with ThreadPoolExecutor(max_workers=2) as executor:
            results = list(executor.map(generate, range(2)))
    finally:
        client.close()

    assert len(results) == 2
    assert maximum_active_requests == 1


@pytest.mark.parametrize("status", [400, 404])
def test_http_errors_are_explicit(status: int) -> None:
    def handle(request: httpx.Request) -> httpx.Response:
        return _response(request, {"error": "model not found"}, status)

    with (
        _client(httpx.MockTransport(handle)) as client,
        pytest.raises(OllamaHTTPError, match="model not found") as error,
    ):
        client.list_models()
    assert error.value.status_code == status


def test_connection_error_does_not_fall_back_to_another_provider() -> None:
    def handle(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("connection refused", request=request)

    settings = OllamaSettings(max_retries=0)
    with (
        _client(httpx.MockTransport(handle), settings=settings) as client,
        pytest.raises(OllamaConnectionError, match="local Ollama"),
    ):
        client.list_models()


def test_timeout_has_a_distinct_error() -> None:
    def handle(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("request timed out", request=request)

    settings = OllamaSettings(max_retries=0)
    with (
        _client(httpx.MockTransport(handle), settings=settings) as client,
        pytest.raises(OllamaTimeoutError, match="timed out"),
    ):
        client.list_models()


def test_transient_server_error_retries_with_configured_delay() -> None:
    attempts = 0
    sleeps: list[float] = []

    def handle(request: httpx.Request) -> httpx.Response:
        nonlocal attempts
        attempts += 1
        if attempts == 1:
            return _response(request, {"error": "busy"}, 503)
        return _response(request, {"models": []})

    settings = OllamaSettings(max_retries=1, retry_delay_seconds=0.25)
    with _client(
        httpx.MockTransport(handle), settings=settings, sleeps=sleeps
    ) as client:
        assert client.list_models() == []

    assert attempts == 2
    assert sleeps == [0.25]


def test_malformed_and_unexpected_api_responses_are_rejected() -> None:
    def malformed(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, content=b"not json", request=request)

    with (
        _client(httpx.MockTransport(malformed)) as client,
        pytest.raises(OllamaResponseError, match="malformed JSON"),
    ):
        client.list_models()

    def wrong_shape(request: httpx.Request) -> httpx.Response:
        return _response(request, {"models": "not a list"})

    with (
        _client(httpx.MockTransport(wrong_shape)) as client,
        pytest.raises(OllamaResponseError, match="models list"),
    ):
        client.list_models()


def test_invalid_prompts_and_local_images_are_rejected(tmp_path: Path) -> None:
    with _client(httpx.MockTransport(lambda request: _response(request, {}))) as client:
        with pytest.raises(OllamaInputError, match="prompt must not be empty"):
            client.generate_text("coder:latest", " ", "prompt")
        with pytest.raises(OllamaInputError, match="does not exist"):
            client.generate_vision(
                "vision:latest", "Describe.", [tmp_path / "missing.png"]
            )
        unsupported = tmp_path / "payload.txt"
        unsupported.write_text("not an image", encoding="utf-8")
        with pytest.raises(OllamaInputError, match="Unsupported image extension"):
            client.generate_vision("vision:latest", "Describe.", [unsupported])


def test_empty_model_generation_response_is_rejected() -> None:
    def handle(request: httpx.Request) -> httpx.Response:
        return _response(
            request,
            {"model": "coder:latest", "response": "", "done": True},
        )

    with (
        _client(httpx.MockTransport(handle)) as client,
        pytest.raises(OllamaResponseError, match="empty or incomplete"),
    ):
        client.generate_text("coder:latest", "System.", "Prompt.")


@pytest.mark.parametrize(
    "response_data",
    [
        {"model": "coder:latest", "response": "partial", "done": False},
        {"model": "coder:latest", "response": "partial"},
    ],
)
def test_incomplete_model_response_is_rejected(
    response_data: dict[str, object],
) -> None:
    def handle(request: httpx.Request) -> httpx.Response:
        return _response(request, response_data)

    with (
        _client(httpx.MockTransport(handle)) as client,
        pytest.raises(OllamaResponseError, match="incomplete"),
    ):
        client.generate_text("coder:latest", "System.", "Prompt.")
