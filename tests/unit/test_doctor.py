from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Self

import pytest
import yaml

from studio.ai.config import BASE_URL_ENVIRONMENT_VARIABLE, DEFAULT_CONFIG_PATH
from studio.ai.ollama_client import ModelInfo, OllamaConnectionError
from studio.cli import main
from studio.doctor import DoctorCheck, run_doctor


class FakeOllamaClient:
    def __init__(self, names: list[str]) -> None:
        self._names = names

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *args: object) -> None:
        return None

    def list_models(self) -> list[ModelInfo]:
        return [ModelInfo(name, name, 1, None, None) for name in self._names]


@pytest.fixture(autouse=True)
def clear_endpoint_override(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv(BASE_URL_ENVIRONMENT_VARIABLE, raising=False)


def _successful_command(
    command: list[str],
    **kwargs: object,
) -> subprocess.CompletedProcess[str]:
    if "manim" in command:
        output = "Manim Community v0.22.1"
    elif "ffprobe" in command:
        output = "ffprobe version test"
    else:
        output = "ffmpeg version test"
    return subprocess.CompletedProcess(command, 0, stdout=output, stderr="")


def _all_tools_found(_: str) -> str:
    return "available"


def test_doctor_reports_configuration_tools_endpoint_and_model_roles() -> None:
    checks = run_doctor(
        client_factory=lambda _settings, _runtime: FakeOllamaClient(
            ["qwen2.5-coder:7b", "qwen2.5vl:3b"]
        ),
        command_runner=_successful_command,
        executable_lookup=_all_tools_found,
    )

    assert all(check.status == "PASS" for check in checks)
    assert {check.name for check in checks} >= {
        "Python",
        "Project configuration",
        "Ollama endpoint",
        "Installed Ollama models",
        "Model role: planner",
        "Model role: coder",
        "Model role: vision",
        "Manim",
        "FFmpeg",
        "FFprobe",
    }


def test_doctor_warns_for_missing_optional_model(tmp_path: Path) -> None:
    raw_config = yaml.safe_load(DEFAULT_CONFIG_PATH.read_text(encoding="utf-8"))
    raw_config["models"]["vision"]["required"] = False
    config_path = tmp_path / "model_config.yaml"
    config_path.write_text(yaml.safe_dump(raw_config), encoding="utf-8")

    checks = run_doctor(
        config_path,
        client_factory=lambda _settings, _runtime: FakeOllamaClient(
            ["qwen2.5-coder:7b"]
        ),
        command_runner=_successful_command,
        executable_lookup=_all_tools_found,
    )

    vision = next(check for check in checks if check.name == "Model role: vision")
    assert vision.status == "WARN"
    assert not any(check.status == "FAIL" for check in checks)


def test_doctor_fails_when_required_model_is_missing() -> None:
    checks = run_doctor(
        client_factory=lambda _settings, _runtime: FakeOllamaClient([]),
        command_runner=_successful_command,
        executable_lookup=_all_tools_found,
    )

    assert any(
        check.status == "FAIL" and check.name == "Model role: planner"
        for check in checks
    )


def test_doctor_distinguishes_unavailable_service() -> None:
    def unavailable(_settings: object, _runtime: object) -> FakeOllamaClient:
        raise OllamaConnectionError("Ollama connection refused")

    checks = run_doctor(
        client_factory=unavailable,
        command_runner=_successful_command,
        executable_lookup=_all_tools_found,
    )

    endpoint = next(check for check in checks if check.name == "Ollama endpoint")
    assert endpoint.status == "FAIL"
    assert "connection refused" in endpoint.message


def test_doctor_cli_returns_failure_status(monkeypatch, capsys) -> None:
    monkeypatch.setattr(
        "studio.cli.run_doctor",
        lambda _path: [DoctorCheck("FAIL", "Ollama endpoint", "unavailable")],
    )

    assert main(["doctor"]) == 1
    assert "FAIL Ollama endpoint" in capsys.readouterr().out


def test_doctor_reports_missing_binary(monkeypatch) -> None:
    def lookup(name: str) -> str | None:
        return None if name == "ffmpeg" else "available"

    checks = run_doctor(
        client_factory=lambda _settings, _runtime: FakeOllamaClient(
            ["qwen2.5-coder:7b", "qwen2.5vl:3b"]
        ),
        command_runner=_successful_command,
        executable_lookup=lookup,
    )

    ffmpeg = next(check for check in checks if check.name == "FFmpeg")
    assert ffmpeg.status == "FAIL"
    assert "not found on PATH" in ffmpeg.message
