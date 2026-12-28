from pathlib import Path

import pytest

from studio.ai.config import (
    BASE_URL_ENVIRONMENT_VARIABLE,
    DEFAULT_CONFIG_PATH,
    AIConfigurationError,
    load_ai_config,
)


def _write_config(path: Path, text: str) -> Path:
    path.write_text(text, encoding="utf-8")
    return path


def test_default_configuration_loads_local_models() -> None:
    config = load_ai_config(environ={})

    assert DEFAULT_CONFIG_PATH.is_file()
    assert config.ollama.base_url == "http://localhost:11434"
    assert config.models.planner.name == "qwen2.5-coder:7b"
    assert config.models.coder.type == "text"
    assert config.models.vision.name == "qwen2.5vl:3b"
    assert config.runtime.sequential_model_execution is True
    assert config.ollama.cloud_fallback is False


def test_local_endpoint_environment_override_is_applied(tmp_path: Path) -> None:
    config = load_ai_config(
        environ={BASE_URL_ENVIRONMENT_VARIABLE: "http://127.0.0.1:11435"}
    )

    assert config.ollama.base_url == "http://127.0.0.1:11435"


@pytest.mark.parametrize(
    "endpoint",
    [
        "https://localhost:11434",
        "http://ollama.example.com:11434",
        "http://localhost:11434/api",
        "http://localhost",
        "",
    ],
)
def test_endpoint_override_must_be_local_http_with_explicit_port(
    endpoint: str,
) -> None:
    with pytest.raises(AIConfigurationError, match="base_url"):
        load_ai_config(environ={BASE_URL_ENVIRONMENT_VARIABLE: endpoint})


def test_cloud_fallback_cannot_be_enabled(tmp_path: Path) -> None:
    config = _write_config(
        tmp_path / "model_config.yaml",
        """
ollama:
  base_url: http://localhost:11434
  cloud_fallback: true
models:
  planner: {name: planner:latest, type: text}
  coder: {name: coder:latest, type: text}
  vision: {name: vision:latest, type: vision}
""",
    )

    with pytest.raises(AIConfigurationError, match="cloud_fallback"):
        load_ai_config(config)


def test_configuration_rejects_wrong_role_type(tmp_path: Path) -> None:
    config = _write_config(
        tmp_path / "model_config.yaml",
        """
ollama:
  base_url: http://localhost:11434
models:
  planner: {name: planner:latest, type: vision}
  coder: {name: coder:latest, type: text}
  vision: {name: vision:latest, type: vision}
""",
    )

    with pytest.raises(AIConfigurationError, match="planner role"):
        load_ai_config(config)


def test_configuration_rejects_malformed_yaml(tmp_path: Path) -> None:
    config = _write_config(tmp_path / "model_config.yaml", "ollama: [")

    with pytest.raises(AIConfigurationError, match="Invalid YAML"):
        load_ai_config(config)


def test_configuration_rejects_unknown_fields(tmp_path: Path) -> None:
    config = _write_config(
        tmp_path / "model_config.yaml",
        """
ollama:
  base_url: http://localhost:11434
  token: do-not-ignore-this
models:
  planner: {name: planner:latest, type: text}
  coder: {name: coder:latest, type: text}
  vision: {name: vision:latest, type: vision}
""",
    )

    with pytest.raises(AIConfigurationError, match="Extra inputs are not permitted"):
        load_ai_config(config)


def test_connect_timeout_cannot_exceed_request_timeout(tmp_path: Path) -> None:
    config = _write_config(
        tmp_path / "model_config.yaml",
        """
ollama:
  base_url: http://localhost:11434
  timeout_seconds: 2
  connect_timeout_seconds: 3
models:
  planner: {name: planner:latest, type: text}
  coder: {name: coder:latest, type: text}
  vision: {name: vision:latest, type: vision}
""",
    )

    with pytest.raises(AIConfigurationError, match="must not exceed"):
        load_ai_config(config)


def test_missing_configuration_has_actionable_error(tmp_path: Path) -> None:
    with pytest.raises(AIConfigurationError, match="Could not read"):
        load_ai_config(tmp_path / "missing.yaml")
