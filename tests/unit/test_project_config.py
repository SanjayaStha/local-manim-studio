import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_project_targets_python_312_and_declares_required_tools() -> None:
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    python_pin = (ROOT / ".python-version").read_text(encoding="utf-8").strip()
    dependencies = project["project"]["dependencies"]
    dev_dependencies = project["dependency-groups"]["dev"]

    assert python_pin == "3.12"
    assert project["project"]["requires-python"] == ">=3.12,<3.13"
    assert any(item.startswith("manim") for item in dependencies)
    assert any(item.startswith("httpx") for item in dependencies)
    assert any(item.startswith("pydantic") for item in dependencies)
    assert any(item.startswith("pyyaml") for item in dependencies)
    assert any(item.startswith("pytest") for item in dev_dependencies)
    assert any(item.startswith("ruff") for item in dev_dependencies)
