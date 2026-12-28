
---
name: Testing and Quality Assurance
description: Test implementation, validation and regression requirements.
applyTo: "tests/**/*.py"
---

# Testing Rules

- Use pytest.
- Write deterministic tests.
- Mock Ollama responses in unit tests.
- Do not require internet access.
- Do not require an actual GPU.
- Separate unit tests from integration tests.
- Test error conditions.
- Test invalid inputs.
- Test retry limits.
- Test filesystem operations using temporary directories.
- Test subprocess failures and timeouts.
- Test video metadata where rendering tests are available.
- Never mark skipped tests as passed.
- Run relevant tests after every implementation change.
