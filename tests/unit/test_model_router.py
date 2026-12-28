import json
from pathlib import Path

import httpx
import pytest

from studio.ai.config import AIConfig, load_ai_config
from studio.ai.model_router import (
    ModelNotAvailableError,
    ModelRoleTypeError,
    ModelRouter,
)
from studio.ai.ollama_client import OllamaClient


def _client_and_router(
    model_names: list[str],
) -> tuple[OllamaClient, ModelRouter]:
    config = load_ai_config()

    def handle(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/api/tags":
            return httpx.Response(
                200,
                json={
                    "models": [{"name": name, "model": name} for name in model_names]
                },
                request=request,
            )
        return httpx.Response(
            200,
            json={
                "model": json.loads(request.content)["model"],
                "response": "ok",
                "done": True,
            },
            request=request,
        )

    client = OllamaClient(
        config.ollama,
        config.runtime,
        transport=httpx.MockTransport(handle),
    )
    return client, ModelRouter(config, client)


def test_roles_resolve_to_configured_text_and_vision_models() -> None:
    config = load_ai_config()
    client, router = _client_and_router(["qwen2.5-coder:7b", "qwen2.5vl:3b"])
    try:
        assert router.resolve("planner").name == "qwen2.5-coder:7b"
        assert router.resolve("coder").type == "text"
        assert router.resolve("vision").name == "qwen2.5vl:3b"
        assert isinstance(config, AIConfig)
    finally:
        client.close()


def test_availability_checks_all_logical_roles() -> None:
    client, router = _client_and_router(["qwen2.5-coder:7b", "qwen2.5vl:3b"])
    try:
        results = router.check_availability()
    finally:
        client.close()

    assert [result.role for result in results] == ["planner", "coder", "vision"]
    assert all(result.available for result in results)


def test_text_generation_uses_the_selected_local_role() -> None:
    client, router = _client_and_router(["qwen2.5-coder:7b"])
    try:
        result = router.generate_text("planner", "System.", "Prompt.")
    finally:
        client.close()

    assert result.model == "qwen2.5-coder:7b"
    assert result.response == "ok"


def test_router_rejects_wrong_modality_and_missing_model() -> None:
    client, router = _client_and_router(["qwen2.5-coder:7b"])
    try:
        with pytest.raises(ModelRoleTypeError, match="not a text model"):
            router.generate_text("vision", "System.", "Prompt.")  # type: ignore[arg-type]
        with pytest.raises(ModelNotAvailableError, match="not installed"):
            router.analyze_image("vision", [Path("missing.png")], "Describe.")
    finally:
        client.close()
