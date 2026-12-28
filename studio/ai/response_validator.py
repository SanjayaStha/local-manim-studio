"""Bounded JSON parsing and Pydantic validation for model responses."""

from __future__ import annotations

import json
from typing import Any

from pydantic import BaseModel, ValidationError

MAX_PRESERVED_RESPONSE_CHARS = 4096
MAX_VALIDATION_DETAIL_CHARS = 1200
MAX_RESPONSE_CHARS = 1_000_000


class AIResponseValidationError(ValueError):
    """Invalid model output with a bounded raw-response excerpt for debugging."""

    def __init__(
        self,
        message: str,
        raw_response: str,
        *,
        max_raw_chars: int = MAX_PRESERVED_RESPONSE_CHARS,
    ) -> None:
        self.raw_response = raw_response[:max_raw_chars]
        self.response_truncated = len(raw_response) > max_raw_chars
        super().__init__(message)


def parse_json_response[T: BaseModel](
    raw_response: str,
    model: type[T] | None = None,
    *,
    max_raw_chars: int = MAX_PRESERVED_RESPONSE_CHARS,
) -> T | dict[str, Any]:
    """Parse an object response and optionally validate it as a Pydantic model."""
    if max_raw_chars <= 0:
        raise ValueError("max_raw_chars must be greater than zero")
    if not isinstance(raw_response, str) or not raw_response.strip():
        raise AIResponseValidationError(
            "Model response is empty or is not text",
            raw_response if isinstance(raw_response, str) else "",
            max_raw_chars=max_raw_chars,
        )
    if len(raw_response) > MAX_RESPONSE_CHARS:
        raise AIResponseValidationError(
            f"Model response exceeds the {MAX_RESPONSE_CHARS}-character limit",
            raw_response,
            max_raw_chars=max_raw_chars,
        )

    json_text = _strip_markdown_fence(raw_response, max_raw_chars)
    try:
        parsed = json.loads(json_text, parse_constant=_reject_non_json_constant)
    except (json.JSONDecodeError, ValueError) as exc:
        raise AIResponseValidationError(
            f"Model response is not valid JSON: {exc}",
            raw_response,
            max_raw_chars=max_raw_chars,
        ) from exc

    if model is None:
        if not isinstance(parsed, dict):
            raise AIResponseValidationError(
                "Expected a JSON object in the model response",
                raw_response,
                max_raw_chars=max_raw_chars,
            )
        return parsed

    try:
        return model.model_validate(parsed)
    except ValidationError as exc:
        errors = exc.errors(include_input=False)
        detail = "; ".join(
            f"{'.'.join(str(part) for part in error['loc'])}: {error['msg']}"
            for error in errors
        )[:MAX_VALIDATION_DETAIL_CHARS]
        raise AIResponseValidationError(
            f"Model response did not match {model.__name__}: {detail}",
            raw_response,
            max_raw_chars=max_raw_chars,
        ) from exc


def _strip_markdown_fence(raw_response: str, max_raw_chars: int) -> str:
    content = raw_response.strip()
    if not content.startswith("```"):
        return content

    lines = content.splitlines()
    if len(lines) < 3 or lines[-1].strip() != "```":
        raise AIResponseValidationError(
            "Markdown-fenced JSON response has an invalid closing fence",
            raw_response,
            max_raw_chars=max_raw_chars,
        )
    language = lines[0][3:].strip().lower()
    if language not in {"", "json"}:
        raise AIResponseValidationError(
            "Markdown code fence must be unlabeled or labeled json",
            raw_response,
            max_raw_chars=max_raw_chars,
        )
    return "\n".join(lines[1:-1]).strip()


def _reject_non_json_constant(value: str) -> None:
    raise ValueError(f"non-standard JSON constant {value}")
