"""Typed HTTP client for the local Ollama API."""

from __future__ import annotations

import base64
import logging
import time
from collections.abc import Callable, Sequence
from contextlib import nullcontext
from dataclasses import dataclass
from pathlib import Path
from threading import Lock
from typing import Literal, Self

import httpx

from studio.ai.config import OllamaSettings, RuntimeSettings

LOGGER = logging.getLogger(__name__)
MAX_IMAGE_BYTES = 20 * 1024 * 1024
MAX_IMAGES_PER_REQUEST = 8
MAX_ERROR_BODY_LENGTH = 2048


class OllamaError(RuntimeError):
    """Base error for local Ollama failures."""


class OllamaConnectionError(OllamaError):
    """Raised when the local Ollama service cannot be reached."""


class OllamaTimeoutError(OllamaError):
    """Raised when an Ollama request times out."""


class OllamaHTTPError(OllamaError):
    """Raised when Ollama returns an unsuccessful HTTP status."""

    def __init__(self, status_code: int, detail: str) -> None:
        self.status_code = status_code
        super().__init__(f"Ollama returned HTTP {status_code}: {detail}")


class OllamaResponseError(OllamaError):
    """Raised when Ollama returns malformed or incomplete JSON."""


class OllamaInputError(OllamaError):
    """Raised when a request contains invalid local input."""


@dataclass(frozen=True)
class ModelInfo:
    name: str
    model: str
    size_bytes: int | None
    digest: str | None
    modified_at: str | None


@dataclass(frozen=True)
class GenerationResult:
    model: str
    response: str
    done: bool


class OllamaClient:
    """Local-only client for model discovery and generate requests."""

    def __init__(
        self,
        settings: OllamaSettings,
        runtime: RuntimeSettings | None = None,
        *,
        transport: httpx.BaseTransport | None = None,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self._settings = settings
        self._runtime = runtime or RuntimeSettings()
        self._sleep = sleep
        self._generation_lock = Lock()
        timeout = httpx.Timeout(
            settings.timeout_seconds,
            connect=settings.connect_timeout_seconds,
        )
        self._http = httpx.Client(
            base_url=settings.base_url,
            timeout=timeout,
            transport=transport,
            trust_env=False,
        )

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *args: object) -> None:
        self.close()

    def close(self) -> None:
        self._http.close()

    def list_models(self) -> list[ModelInfo]:
        """Return models reported by the configured local Ollama service."""
        payload = self._request_json("GET", "/api/tags")
        models = payload.get("models")
        if not isinstance(models, list):
            raise OllamaResponseError("Ollama /api/tags response has no models list")

        result: list[ModelInfo] = []
        for item in models:
            if not isinstance(item, dict):
                raise OllamaResponseError("Ollama returned an invalid model entry")
            name = item.get("name")
            model = item.get("model", name)
            if not isinstance(name, str) or not name.strip():
                raise OllamaResponseError("Ollama returned a model with no name")
            if not isinstance(model, str) or not model.strip():
                raise OllamaResponseError(
                    f"Ollama returned invalid model metadata for {name}"
                )
            size = item.get("size")
            if size is not None and (not isinstance(size, int) or size < 0):
                raise OllamaResponseError(
                    f"Ollama returned an invalid size for model {name}"
                )
            digest = item.get("digest")
            modified_at = item.get("modified_at")
            result.append(
                ModelInfo(
                    name=name,
                    model=model,
                    size_bytes=size,
                    digest=digest if isinstance(digest, str) else None,
                    modified_at=(modified_at if isinstance(modified_at, str) else None),
                )
            )
        return result

    def generate_text(
        self,
        model: str,
        system_prompt: str,
        user_prompt: str,
        *,
        temperature: float = 0.2,
        max_output_tokens: int = 1024,
        response_format: Literal["json"] | dict[str, object] | None = None,
    ) -> GenerationResult:
        """Generate text without streaming from a locally installed model."""
        self._validate_model_name(model)
        self._validate_prompt(system_prompt, "system prompt")
        self._validate_prompt(user_prompt, "user prompt")
        self._validate_options(temperature, max_output_tokens)
        if (
            response_format is not None
            and response_format != "json"
            and (not isinstance(response_format, dict) or not response_format)
        ):
            raise OllamaInputError(
                "response_format must be 'json', a non-empty schema, or None"
            )

        payload: dict[str, object] = {
            "model": model,
            "system": system_prompt,
            "prompt": user_prompt,
            "stream": False,
            "options": {
                "temperature": temperature,
                "num_predict": max_output_tokens,
            },
        }
        if response_format is not None:
            payload["format"] = response_format
        if self._runtime.unload_after_request:
            payload["keep_alive"] = 0

        return self._generate(payload, model)

    def generate_vision(
        self,
        model: str,
        prompt: str,
        image_paths: Sequence[Path],
        *,
        temperature: float = 0.2,
        max_output_tokens: int = 1024,
    ) -> GenerationResult:
        """Analyze local images using Ollama's base64 image input format."""
        self._validate_model_name(model)
        self._validate_prompt(prompt, "vision prompt")
        self._validate_options(temperature, max_output_tokens)
        if not image_paths:
            raise OllamaInputError("At least one local image path is required")
        if len(image_paths) > MAX_IMAGES_PER_REQUEST:
            raise OllamaInputError(
                f"At most {MAX_IMAGES_PER_REQUEST} images are allowed per request"
            )

        encoded_images: list[str] = []
        total_size = 0
        for image_path in image_paths:
            path = Path(image_path)
            if path.suffix.lower() not in {".png", ".jpg", ".jpeg", ".webp"}:
                raise OllamaInputError(
                    f"Unsupported image extension for local image: {path}"
                )
            try:
                if not path.is_file():
                    raise OllamaInputError(f"Image file does not exist: {path}")
                size = path.stat().st_size
                total_size += size
                if size <= 0 or total_size > MAX_IMAGE_BYTES:
                    raise OllamaInputError(
                        f"Image input must be non-empty and total no more than "
                        f"{MAX_IMAGE_BYTES} bytes"
                    )
                encoded_images.append(
                    base64.b64encode(path.read_bytes()).decode("ascii")
                )
            except OSError as exc:
                raise OllamaInputError(
                    f"Could not read local image {path}: {exc}"
                ) from exc

        payload: dict[str, object] = {
            "model": model,
            "prompt": prompt,
            "images": encoded_images,
            "stream": False,
            "options": {
                "temperature": temperature,
                "num_predict": max_output_tokens,
            },
        }
        if self._runtime.unload_after_request:
            payload["keep_alive"] = 0
        return self._generate(payload, model)

    @staticmethod
    def _validate_model_name(model: str) -> None:
        if not model or not model.strip() or any(char.isspace() for char in model):
            raise OllamaInputError("Model name must be non-empty and contain no spaces")

    @staticmethod
    def _validate_prompt(prompt: str, label: str) -> None:
        if not prompt or not prompt.strip():
            raise OllamaInputError(f"{label.capitalize()} must not be empty")

    @staticmethod
    def _validate_options(temperature: float, max_output_tokens: int) -> None:
        if not 0 <= temperature <= 2:
            raise OllamaInputError("Temperature must be between 0 and 2")
        if not 1 <= max_output_tokens <= 8192:
            raise OllamaInputError("max_output_tokens must be between 1 and 8192")

    def _generate(
        self,
        payload: dict[str, object],
        requested_model: str,
    ) -> GenerationResult:
        guard = (
            self._generation_lock
            if self._runtime.sequential_model_execution
            else nullcontext()
        )
        with guard:
            data = self._request_json("POST", "/api/generate", payload)
        response = data.get("response")
        model = data.get("model", requested_model)
        done = data.get("done")
        if not isinstance(response, str) or not response.strip() or done is not True:
            raise OllamaResponseError(
                f"Ollama returned an empty or incomplete response for {requested_model}"
            )
        if not isinstance(model, str):
            raise OllamaResponseError(
                f"Ollama returned invalid generation metadata for {requested_model}"
            )
        return GenerationResult(model=model, response=response, done=done)

    def _request_json(
        self,
        method: str,
        path: str,
        payload: dict[str, object] | None = None,
    ) -> dict[str, object]:
        for attempt in range(self._settings.max_retries + 1):
            try:
                response = self._http.request(method, path, json=payload)
            except httpx.TimeoutException as exc:
                if attempt < self._settings.max_retries:
                    self._retry(attempt, method, path, "timeout")
                    continue
                raise OllamaTimeoutError(
                    f"Ollama request to {path} timed out after {attempt + 1} attempts"
                ) from exc
            except httpx.NetworkError as exc:
                if attempt < self._settings.max_retries:
                    self._retry(attempt, method, path, "connection error")
                    continue
                raise OllamaConnectionError(
                    f"Could not connect to local Ollama at {self._settings.base_url}: "
                    f"{exc}"
                ) from exc

            if (
                response.status_code == 429 or response.status_code >= 500
            ) and attempt < self._settings.max_retries:
                self._retry(attempt, method, path, f"HTTP {response.status_code}")
                continue
            if response.is_error:
                detail = response.text[:MAX_ERROR_BODY_LENGTH].strip()
                raise OllamaHTTPError(response.status_code, detail or "no details")
            try:
                data = response.json()
            except ValueError as exc:
                raise OllamaResponseError(
                    f"Ollama returned malformed JSON for {path}"
                ) from exc
            if not isinstance(data, dict):
                raise OllamaResponseError(
                    f"Ollama returned an unexpected JSON type for {path}"
                )
            return data

        raise OllamaError(f"Ollama request to {path} exhausted its retry limit")

    def _retry(self, attempt: int, method: str, path: str, reason: str) -> None:
        delay = self._settings.retry_delay_seconds
        LOGGER.warning(
            "Retrying local Ollama request %s %s after %s (attempt %d)",
            method,
            path,
            reason,
            attempt + 1,
        )
        if delay:
            self._sleep(delay)
