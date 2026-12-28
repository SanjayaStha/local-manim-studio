"""Command-line entry point for local environment diagnostics."""

from __future__ import annotations

import argparse
from pathlib import Path

from studio.ai.config import DEFAULT_CONFIG_PATH
from studio.doctor import run_doctor


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)
    doctor_parser = subparsers.add_parser(
        "doctor", help="check the Python, local Ollama, Manim, and FFmpeg setup"
    )
    doctor_parser.add_argument(
        "--config",
        type=Path,
        default=DEFAULT_CONFIG_PATH,
        help="path to the local model YAML configuration",
    )
    arguments = parser.parse_args(argv)

    if arguments.command == "doctor":
        checks = run_doctor(arguments.config)
        for check in checks:
            print(f"{check.status} {check.name}: {check.message}")
        return 1 if any(check.status == "FAIL" for check in checks) else 0

    parser.error(f"Unsupported command: {arguments.command}")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
