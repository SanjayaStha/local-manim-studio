"""Environment and local Ollama diagnostics."""

from __future__ import annotations

import shutil
import subprocess
import sys
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from studio.ai.config import (
    DEFAULT_CONFIG_PATH,
    AIConfigurationError,
    OllamaSettings,
    RuntimeSettings,
    load_ai_config,
)
from studio.ai.ollama_client import ModelInfo, OllamaClient, OllamaError

CheckStatus = Literal["PASS", "WARN", "FAIL"]
CommandRunner = Callable[..., subprocess.CompletedProcess[str]]
ExecutableLookup = Callable[[str], str | None]
ClientFactory = Callable[[OllamaSettings, RuntimeSettings], OllamaClient]


@dataclass(frozen=True)
class DoctorCheck:
    status: CheckStatus
    name: str
    message: str


def run_doctor(
    config_path: Path | None = None,
    *,
    client_factory: ClientFactory | None = None,
    command_runner: CommandRunner | None = None,
    executable_lookup: ExecutableLookup | None = None,
) -> list[DoctorCheck]:
    """Run local environment checks without downloading models or using cloud APIs."""
    run_command = command_runner or subprocess.run
    find_executable = executable_lookup or shutil.which
    checks: list[DoctorCheck] = []

    python_ok = sys.version_info[:2] == (3, 12)
    checks.append(
        DoctorCheck(
            "PASS" if python_ok else "FAIL",
            "Python",
            f"{sys.version.split()[0]} (required: 3.12)",
        )
    )

    try:
        config = load_ai_config(config_path or DEFAULT_CONFIG_PATH)
    except AIConfigurationError as exc:
        checks.append(DoctorCheck("FAIL", "Project configuration", str(exc)))
        checks.append(
            DoctorCheck(
                "FAIL",
                "Ollama endpoint",
                "Cannot check local Ollama because configuration did not load",
            )
        )
        _append_tool_checks(checks, run_command, find_executable)
        return checks

    checks.append(
        DoctorCheck(
            "PASS",
            "Project configuration",
            f"Valid configuration loaded from {config_path or DEFAULT_CONFIG_PATH}",
        )
    )
    _append_tool_checks(checks, run_command, find_executable)

    models: list[ModelInfo] | None = None
    factory = client_factory or OllamaClient
    try:
        with factory(config.ollama, config.runtime) as client:
            models = client.list_models()
    except OllamaError as exc:
        checks.append(DoctorCheck("FAIL", "Ollama endpoint", str(exc)))
    else:
        checks.append(
            DoctorCheck(
                "PASS",
                "Ollama endpoint",
                f"Local service available at {config.ollama.base_url}",
            )
        )

    if models is None:
        checks.append(
            DoctorCheck(
                "FAIL",
                "Installed Ollama models",
                "Could not retrieve model tags from the local service",
            )
        )
    elif models:
        names = ", ".join(sorted(model.name for model in models))
        checks.append(DoctorCheck("PASS", "Installed Ollama models", names))
    else:
        checks.append(
            DoctorCheck(
                "WARN",
                "Installed Ollama models",
                "Ollama is available but has no installed model tags",
            )
        )

    installed_names = {model.name for model in models} if models is not None else set()
    for role in ("planner", "coder", "vision"):
        definition = getattr(config.models, role)
        if models is not None and definition.name in installed_names:
            checks.append(
                DoctorCheck(
                    "PASS",
                    f"Model role: {role}",
                    f"Configured model tag is installed: {definition.name}",
                )
            )
        else:
            status: CheckStatus = "FAIL" if definition.required else "WARN"
            message = (
                f"Required model tag is missing: {definition.name}"
                if models is not None
                else f"Could not verify configured model tag: {definition.name}"
            )
            checks.append(DoctorCheck(status, f"Model role: {role}", message))

    return checks


def _append_tool_checks(
    checks: list[DoctorCheck],
    command_runner: CommandRunner,
    executable_lookup: ExecutableLookup,
) -> None:
    commands = (
        ("Manim", [sys.executable, "-m", "manim", "--version"], None),
        ("FFmpeg", ["ffmpeg", "-version"], "ffmpeg"),
        ("FFprobe", ["ffprobe", "-version"], "ffprobe"),
    )
    for name, command, executable in commands:
        if executable is not None and executable_lookup(executable) is None:
            checks.append(
                DoctorCheck("FAIL", name, f"Executable not found on PATH: {executable}")
            )
            continue
        try:
            result = command_runner(
                command,
                check=False,
                capture_output=True,
                text=True,
                timeout=15,
            )
        except subprocess.TimeoutExpired:
            checks.append(DoctorCheck("FAIL", name, "Version check timed out"))
            continue
        except OSError as exc:
            checks.append(
                DoctorCheck("FAIL", name, f"Could not run version check: {exc}")
            )
            continue
        if result.returncode != 0:
            detail = (result.stderr or result.stdout).strip()
            checks.append(DoctorCheck("FAIL", name, detail or "Version check failed"))
            continue
        version = (result.stdout or result.stderr).splitlines()
        checks.append(
            DoctorCheck(
                "PASS",
                name,
                version[0].strip() if version else "Available",
            )
        )
