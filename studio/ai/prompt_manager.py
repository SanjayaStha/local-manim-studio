"""Load and render bounded Markdown prompt templates."""

from __future__ import annotations

import re
from pathlib import Path
from string import Template

DEFAULT_PROMPT_DIRECTORY = Path(__file__).resolve().parents[2] / "templates" / "prompts"
_TEMPLATE_NAME_PATTERN = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,79}\Z")
DEFAULT_MAX_TEMPLATE_BYTES = 64 * 1024


class PromptTemplateError(RuntimeError):
    """Raised when a prompt template is missing, invalid, or renders empty."""


class PromptManager:
    """Load templates by safe logical name and substitute explicit values."""

    def __init__(
        self,
        template_directory: Path = DEFAULT_PROMPT_DIRECTORY,
        *,
        max_template_bytes: int = DEFAULT_MAX_TEMPLATE_BYTES,
    ) -> None:
        if max_template_bytes <= 0:
            raise ValueError("max_template_bytes must be greater than zero")
        self._template_directory = template_directory.resolve()
        self._max_template_bytes = max_template_bytes

    def load(self, name: str) -> Template:
        if not _TEMPLATE_NAME_PATTERN.fullmatch(name):
            raise PromptTemplateError(
                "Prompt template name must contain only letters, digits, "
                "underscores, or hyphens"
            )
        path = (self._template_directory / f"{name}.md").resolve()
        if not path.is_relative_to(self._template_directory):
            raise PromptTemplateError("Prompt template path escapes its directory")
        try:
            if not path.is_file():
                raise PromptTemplateError(f"Prompt template does not exist: {path}")
            if path.stat().st_size > self._max_template_bytes:
                raise PromptTemplateError(
                    f"Prompt template exceeds {self._max_template_bytes} bytes: {path}"
                )
            content = path.read_text(encoding="utf-8")
        except OSError as exc:
            raise PromptTemplateError(
                f"Could not read prompt template {path}: {exc}"
            ) from exc
        if not content.strip():
            raise PromptTemplateError(f"Prompt template is empty: {path}")
        return Template(content)

    def render(self, name: str, **values: str) -> str:
        template = self.load(name)
        for match in template.pattern.finditer(template.template):
            variable = match.group("named") or match.group("braced")
            if variable is None:
                if match.group("invalid") is not None:
                    raise PromptTemplateError(
                        f"Prompt template '{name}' contains an invalid placeholder"
                    )
                continue
            if variable not in values:
                raise PromptTemplateError(
                    f"Could not render prompt template '{name}': "
                    f"missing value for '{variable}'"
                )
            if not isinstance(values[variable], str) or not values[variable].strip():
                raise PromptTemplateError(
                    f"Prompt template value '{variable}' must not be empty"
                )
        try:
            rendered = template.substitute(values)
        except (KeyError, ValueError) as exc:
            raise PromptTemplateError(
                f"Could not render prompt template '{name}': {exc}"
            ) from exc
        if not rendered.strip():
            raise PromptTemplateError(
                f"Prompt template '{name}' rendered an empty prompt"
            )
        return rendered
