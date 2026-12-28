"""Validated configuration for the local Ollama integration."""

from __future__ import annotations

import os
from collections.abc import Mapping
from pathlib import Path
from typing import Literal, Self
from urllib.parse import urlsplit

import yaml
from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    ValidationError,
    field_validator,
    model_validator,
)

DEFAULT_CONFIG_PATH = (
    Path(__file__).resolve().parents[2] / "config" / "model_config.yaml"
)
BASE_URL_ENVIRONMENT_VARIABLE = "LOCAL_MANIM_OLLAMA_BASE_URL"


class AIConfigurationError(RuntimeError):
    """Raised when the local AI configuration is missing or invalid."""


class OllamaSettings(BaseModel):
    model_config = ConfigDict(extra="forbid")

    base_url: str = "http://localhost:11434"
    timeout_seconds: float = Field(default=180, gt=0, le=900)
    connect_timeout_seconds: float = Field(default=10, gt=0, le=60)
    max_retries: int = Field(default=2, ge=0, le=5)
    retry_delay_seconds: float = Field(default=2, ge=0, le=30)
    cloud_fallback: Literal[False] = False

    @model_validator(mode="after")
    def validate_timeout_order(self) -> Self:
        if self.connect_timeout_seconds > self.timeout_seconds:
            raise ValueError("connect_timeout_seconds must not exceed timeout_seconds")
        return self

    @field_validator("base_url")
    @classmethod
    def require_local_http_endpoint(cls, value: str) -> str:
        normalized = value.strip()
        try:
            parsed = urlsplit(normalized)
            host = parsed.hostname
            port = parsed.port
        except ValueError as exc:
            raise ValueError("base_url must be a valid local HTTP URL") from exc

        if (
            parsed.scheme != "http"
            or host is None
            or host.lower() not in {"localhost", "127.0.0.1", "::1"}
            or port is None
            or not 1 <= port <= 65535
            or parsed.path not in {"", "/"}
            or parsed.query
            or parsed.fragment
            or parsed.username
            or parsed.password
        ):
            raise ValueError(
                "base_url must use HTTP on localhost, 127.0.0.1, or ::1 "
                "with an explicit port and no credentials or URL path"
            )
        return f"http://{parsed.netloc}"


class ModelDefinition(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=200)
    type: Literal["text", "vision"]
    required: bool = True

    @field_validator("name")
    @classmethod
    def validate_model_name(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized or any(character.isspace() for character in normalized):
            raise ValueError("model name must be non-empty and contain no whitespace")
        return normalized


class ModelRoles(BaseModel):
    model_config = ConfigDict(extra="forbid")

    planner: ModelDefinition
    coder: ModelDefinition
    vision: ModelDefinition

    @model_validator(mode="after")
    def validate_role_types(self) -> Self:
        for role in ("planner", "coder"):
            if getattr(self, role).type != "text":
                raise ValueError(f"{role} role must use a text model")
        if self.vision.type != "vision":
            raise ValueError("vision role must use a vision model")
        return self


class RuntimeSettings(BaseModel):
    model_config = ConfigDict(extra="forbid")

    unload_after_request: bool = False
    sequential_model_execution: bool = True


class AIConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    ollama: OllamaSettings
    models: ModelRoles
    runtime: RuntimeSettings = RuntimeSettings()


def load_ai_config(
    path: Path | None = None,
    *,
    environ: Mapping[str, str] | None = None,
) -> AIConfig:
    """Load YAML configuration and apply the optional local endpoint override."""
    config_path = path or DEFAULT_CONFIG_PATH
    try:
        with config_path.open("r", encoding="utf-8") as config_file:
            raw_config = yaml.safe_load(config_file)
    except OSError as exc:
        raise AIConfigurationError(
            f"Could not read AI configuration at {config_path}: {exc}"
        ) from exc
    except yaml.YAMLError as exc:
        raise AIConfigurationError(
            f"Invalid YAML in AI configuration at {config_path}: {exc}"
        ) from exc

    if not isinstance(raw_config, dict):
        raise AIConfigurationError(
            f"AI configuration at {config_path} must contain a YAML mapping"
        )

    environment = os.environ if environ is None else environ
    endpoint_override = environment.get(BASE_URL_ENVIRONMENT_VARIABLE)
    if endpoint_override is not None:
        ollama_config = raw_config.get("ollama", {})
        if not isinstance(ollama_config, dict):
            raise AIConfigurationError("'ollama' configuration must be a mapping")
        raw_config = dict(raw_config)
        raw_config["ollama"] = {
            **ollama_config,
            "base_url": endpoint_override,
        }

    try:
        return AIConfig.model_validate(raw_config)
    except ValidationError as exc:
        raise AIConfigurationError(
            f"Invalid AI configuration at {config_path}: {exc}"
        ) from exc
