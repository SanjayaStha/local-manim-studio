
---
name: Python Engineering
description: Python architecture, coding standards and maintainability rules.
applyTo: "studio/**/*.py,library/**/*.py,tests/**/*.py"
---

# Python Engineering Rules

- Use Python 3.12.
- Use type hints for public functions and classes.
- Use pathlib for filesystem operations.
- Use logging instead of print for application logs.
- Use Pydantic for structured configuration and data validation.
- Keep functions focused and testable.
- Avoid circular imports.
- Avoid global mutable state.
- Use dependency injection where it improves testability.
- Handle exceptions explicitly.
- Never swallow exceptions silently.
- Use subprocess argument lists instead of shell command strings.
- Add pytest coverage for new functionality.
- Follow Ruff formatting and linting conventions.
- Do not add dependencies without justification.
