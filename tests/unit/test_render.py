import subprocess
from fractions import Fraction
from pathlib import Path
from unittest.mock import patch

import pytest

from studio.render import (
    PROJECT_RELATIVE_PATH,
    RenderError,
    build_render_command,
    render_scene,
)
from studio.video import VideoMetadata


def _make_scene_project(root: Path) -> Path:
    project_dir = root / PROJECT_RELATIVE_PATH
    project_dir.mkdir(parents=True)
    scene = project_dir / "scene.py"
    scene.write_text("class JavaVariableAssignment: pass\n", encoding="utf-8")
    return scene


def test_preview_command_uses_cairo_low_quality_and_project_media_dir(
    tmp_path: Path,
) -> None:
    scene = _make_scene_project(tmp_path)

    command, media_dir = build_render_command("preview", repository_root=tmp_path)

    assert "-ql" in command
    assert "--renderer=cairo" in command
    assert ["--resolution", "864,486"] == command[
        command.index("--resolution") : command.index("--resolution") + 2
    ]
    assert ["--fps", "15"] == command[
        command.index("--fps") : command.index("--fps") + 2
    ]
    assert str(scene) in command
    assert media_dir == scene.parent / "renders" / "previews"


def test_final_command_sets_1080p_30_fps_cairo(tmp_path: Path) -> None:
    _make_scene_project(tmp_path)

    command, media_dir = build_render_command("final", repository_root=tmp_path)

    assert "--renderer=cairo" in command
    assert ["--resolution", "1920,1080"] == command[
        command.index("--resolution") : command.index("--resolution") + 2
    ]
    assert ["--fps", "30"] == command[
        command.index("--fps") : command.index("--fps") + 2
    ]
    assert media_dir == (
        tmp_path / PROJECT_RELATIVE_PATH / "renders" / "final"
    )


def test_render_rejects_missing_scene_source(tmp_path: Path) -> None:
    with pytest.raises(RenderError, match="scene source does not exist"):
        build_render_command("preview", repository_root=tmp_path)


def test_render_reports_nonzero_manim_exit(tmp_path: Path) -> None:
    _make_scene_project(tmp_path)
    result = subprocess.CompletedProcess(
        args=["manim"], returncode=2, stdout="", stderr="latex error"
    )

    with (
        patch("studio.render.subprocess.run", return_value=result),
        pytest.raises(RenderError, match="latex error"),
    ):
        render_scene("preview", repository_root=tmp_path)


def test_render_reports_missing_output_after_successful_process(
    tmp_path: Path,
) -> None:
    _make_scene_project(tmp_path)
    result = subprocess.CompletedProcess(args=["manim"], returncode=0)

    with (
        patch("studio.render.subprocess.run", return_value=result),
        pytest.raises(RenderError, match="did not create"),
    ):
        render_scene("preview", repository_root=tmp_path)


def test_render_returns_and_validates_output(tmp_path: Path) -> None:
    scene = _make_scene_project(tmp_path)
    media_dir = scene.parent / "renders" / "previews"
    expected_video = media_dir / "videos" / "scene" / "486p15" / (
        "JavaVariableAssignment.mp4"
    )

    def successful_render(*args: object, **kwargs: object) -> subprocess.CompletedProcess[str]:
        expected_video.parent.mkdir(parents=True)
        expected_video.write_bytes(b"video")
        return subprocess.CompletedProcess(args=["manim"], returncode=0)

    metadata = VideoMetadata(
        path=expected_video,
        codec="h264",
        width=864,
        height=486,
        frame_rate=Fraction(15),
        duration_seconds=5,
        frame_count=75,
        container="mp4",
        size_bytes=5,
        audio_stream_count=0,
    )
    with (
        patch("studio.render.subprocess.run", side_effect=successful_render),
        patch("studio.render.validate_video", return_value=metadata) as validate,
        patch("studio.render.verify_video_playable") as decode,
    ):
        rendered_path, rendered_metadata = render_scene(
            "preview", repository_root=tmp_path
        )

    assert rendered_path == expected_video
    assert rendered_metadata is metadata
    validate.assert_called_once()
    decode.assert_called_once_with(expected_video)
