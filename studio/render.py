"""Small CLI for rendering the Phase 1 Java variable-assignment scene."""

from __future__ import annotations

import argparse
import logging
import subprocess
import sys
from pathlib import Path
from typing import Literal

from studio.video import (
    VideoMetadata,
    VideoValidationError,
    validate_video,
    verify_video_playable,
)

Quality = Literal["preview", "final"]
REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
PROJECT_RELATIVE_PATH = Path("projects") / "java-variable-assignment"
SCENE_FILENAME = "scene.py"
SCENE_CLASS = "JavaVariableAssignment"
LOGGER = logging.getLogger(__name__)


class RenderError(RuntimeError):
    """Raised when Manim cannot render or validate the requested scene."""


def build_render_command(
    quality: Quality,
    *,
    repository_root: Path = REPOSITORY_ROOT,
) -> tuple[list[str], Path]:
    """Build the Manim argument list and media directory for a quality preset."""
    if quality not in ("preview", "final"):
        raise ValueError(f"Unsupported render quality: {quality}")

    project_dir = repository_root / PROJECT_RELATIVE_PATH
    scene_path = project_dir / SCENE_FILENAME
    if not scene_path.is_file():
        raise RenderError(f"Manim scene source does not exist: {scene_path}")

    media_dir = project_dir / "renders" / (
        "previews" if quality == "preview" else "final"
    )
    command = [
        sys.executable,
        "-m",
        "manim",
        "--renderer=cairo",
    ]
    if quality == "preview":
        command.extend(["-ql", "--resolution", "864,486", "--fps", "15"])
    else:
        command.extend(
            [
                "-qh",
                "--resolution",
                "1920,1080",
                "--fps",
                "30",
            ]
        )
    command.extend(
        [
            "--media_dir",
            str(media_dir),
            str(scene_path),
            SCENE_CLASS,
        ]
    )
    return command, media_dir


def _find_rendered_scene(media_dir: Path) -> Path:
    matches = list(media_dir.rglob(f"{SCENE_CLASS}.mp4"))
    if not matches:
        raise RenderError(
            f"Manim exited successfully but did not create "
            f"{SCENE_CLASS}.mp4 under {media_dir}"
        )
    if len(matches) > 1:
        raise RenderError(
            f"Expected one rendered scene under {media_dir}, found {len(matches)}"
        )
    return matches[0]


def render_scene(
    quality: Quality,
    *,
    repository_root: Path = REPOSITORY_ROOT,
    timeout_seconds: float = 600,
) -> tuple[Path, VideoMetadata]:
    """Render the scene, validate its MP4, and return its path and metadata."""
    command, media_dir = build_render_command(
        quality, repository_root=repository_root
    )
    media_dir.mkdir(parents=True, exist_ok=True)
    LOGGER.info("Running Manim: %s", subprocess.list2cmdline(command))

    try:
        result = subprocess.run(
            command,
            cwd=repository_root,
            check=False,
            capture_output=True,
            text=True,
            timeout=timeout_seconds,
        )
    except FileNotFoundError as exc:
        raise RenderError(
            f"Could not start Manim using {sys.executable}: {exc}"
        ) from exc
    except subprocess.TimeoutExpired as exc:
        raise RenderError(
            f"Manim render exceeded the {timeout_seconds}-second timeout"
        ) from exc

    if result.returncode != 0:
        details = (result.stderr or result.stdout).strip()
        if len(details) > 4000:
            details = details[-4000:]
        raise RenderError(
            f"Manim exited with status {result.returncode}."
            + (f"\n{details}" if details else "")
        )

    video_path = _find_rendered_scene(media_dir)
    try:
        if quality == "final":
            metadata = validate_video(
                video_path,
                expected_resolution=(1920, 1080),
                expected_fps=30,
                minimum_duration=1,
                maximum_duration=60,
                require_no_audio=True,
            )
        else:
            metadata = validate_video(
                video_path,
                expected_resolution=(864, 486),
                expected_fps=15,
                minimum_duration=1,
                maximum_duration=60,
                require_no_audio=True,
            )
        verify_video_playable(video_path)
    except VideoValidationError as exc:
        raise RenderError(f"Rendered video failed validation: {exc}") from exc

    return video_path, metadata


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--quality",
        choices=("preview", "final"),
        required=True,
        help="Render a low-quality preview or a 1080p/30 FPS final.",
    )
    arguments = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")

    try:
        video_path, metadata = render_scene(arguments.quality)
    except (RenderError, VideoValidationError) as exc:
        LOGGER.error("%s", exc)
        return 1

    LOGGER.info(
        "Validated %s (%dx%d, %s FPS, %.2f seconds, %d bytes)",
        video_path,
        metadata.width,
        metadata.height,
        metadata.frame_rate,
        metadata.duration_seconds,
        metadata.size_bytes,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
