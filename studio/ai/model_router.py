"""Role-based routing to the configured local Ollama models."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from studio.ai.config import AIConfig, ModelDefinition
from studio.ai.ollama_client import (
    GenerationResult,
    OllamaClient,
)

ModelRole = Literal["planner", "coder", "vision"]
_MODEL_ROLES = ("planner", "coder", "vision")


class ModelRouterError(RuntimeError):
    """Raised when a model role cannot be resolved or used."""


class ModelNotAvailableError(ModelRouterError):
    """Raised when the model configured for a role is not installed locally."""


class ModelRoleTypeError(ModelRouterError):
    """Raised when a role is used for the wrong modality."""


@dataclass(frozen=True)
class RoleAvailability:
    role: ModelRole
    model_name: str
    required: bool
    available: bool


class ModelRouter:
    """Resolve logical roles and prevent cross-modality model use."""

    def __init__(self, config: AIConfig, client: OllamaClient) -> None:
        self._config = config
        self._client = client

    def resolve(self, role: ModelRole) -> ModelDefinition:
        if role not in _MODEL_ROLES:
            raise ModelRouterError(f"Unknown model role: {role}")
        return getattr(self._config.models, role)

    def check_availability(self) -> list[RoleAvailability]:
        """Check all configured roles using one Ollama model-list request."""
        installed = {model.name for model in self._client.list_models()}
        availability: list[RoleAvailability] = []
        for role in _MODEL_ROLES:
            definition = self.resolve(role)
            availability.append(
                RoleAvailability(
                    role=role,
                    model_name=definition.name,
                    required=definition.required,
                    available=definition.name in installed,
                )
            )
        return availability

    def generate_text(
        self,
        role: Literal["planner", "coder"],
        system_prompt: str,
        user_prompt: str,
        *,
        temperature: float = 0.2,
        max_output_tokens: int = 1024,
        response_format: Literal["json"] | dict[str, object] | None = None,
    ) -> GenerationResult:
        """Generate text through a configured text role."""
        model = self._require_role(role, "text")
        return self._client.generate_text(
            model.name,
            system_prompt,
            user_prompt,
            temperature=temperature,
            max_output_tokens=max_output_tokens,
            response_format=response_format,
        )

    def analyze_image(
        self,
        role: ModelRole,
        image_paths: Sequence[str | Path],
        prompt: str,
        *,
        temperature: float = 0.2,
        max_output_tokens: int = 1024,
    ) -> GenerationResult:
        """Analyze local images using the configured vision role."""
        model = self._require_role(role, "vision")
        return self._client.generate_vision(
            model.name,
            prompt,
            [Path(path) for path in image_paths],
            temperature=temperature,
            max_output_tokens=max_output_tokens,
        )

    def _require_role(
        self, role: ModelRole, expected_type: Literal["text", "vision"]
    ) -> ModelDefinition:
        definition = self.resolve(role)
        if definition.type != expected_type:
            raise ModelRoleTypeError(
                f"Role '{role}' uses a {definition.type} model, "
                f"not a {expected_type} model"
            )
        installed = {model.name for model in self._client.list_models()}
        if definition.name not in installed:
            raise ModelNotAvailableError(
                f"Configured {role} model '{definition.name}' is not installed "
                "in the local Ollama service"
            )
        return definition
