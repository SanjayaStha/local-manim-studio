from pathlib import Path

import pytest

from studio.ai.prompt_manager import PromptManager, PromptTemplateError


def test_loads_and_renders_named_template(tmp_path: Path) -> None:
    (tmp_path / "task.md").write_text("Task: $task", encoding="utf-8")
    manager = PromptManager(tmp_path)

    assert manager.render("task", task="Explain variables") == (
        "Task: Explain variables"
    )


def test_missing_template_variable_is_clear(tmp_path: Path) -> None:
    (tmp_path / "task.md").write_text("Task: $task", encoding="utf-8")

    with pytest.raises(PromptTemplateError, match="missing value for 'task'"):
        PromptManager(tmp_path).render("task")


def test_empty_template_variable_is_rejected(tmp_path: Path) -> None:
    (tmp_path / "task.md").write_text("Task: $task", encoding="utf-8")

    with pytest.raises(PromptTemplateError, match="must not be empty"):
        PromptManager(tmp_path).render("task", task="  ")


def test_missing_empty_oversized_and_traversal_templates_are_rejected(
    tmp_path: Path,
) -> None:
    (tmp_path / "empty.md").write_text("  ", encoding="utf-8")
    (tmp_path / "large.md").write_text("x" * 17, encoding="utf-8")
    manager = PromptManager(tmp_path, max_template_bytes=16)

    with pytest.raises(PromptTemplateError, match="does not exist"):
        manager.load("missing")
    with pytest.raises(PromptTemplateError, match="empty"):
        manager.load("empty")
    with pytest.raises(PromptTemplateError, match="exceeds"):
        manager.load("large")
    with pytest.raises(PromptTemplateError, match="name"):
        manager.load("../outside")
