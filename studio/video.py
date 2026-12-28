"""Video metadata and decode validation for rendered MP4 files."""

from __future__ import annotations

import json
import math
import subprocess
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path
from typing import Any


class VideoValidationError(RuntimeError):
    """Raised when a rendered video is missing, invalid, or unreadable."""


@dataclass(frozen=True)
class VideoMetadata:
    path: Path
    codec: str
    width: int
    height: int
    frame_rate: Fraction
    duration_seconds: float
    frame_count: int
    container: str
    size_bytes: int
    audio_stream_count: int


def _require_nonempty_file(path: Path) -> None:
    if not path.is_file():
        raise VideoValidationError(f"Video file does not exist: {path}")
    if path.stat().st_size == 0:
        raise VideoValidationError(f"Video file is empty: {path}")


def probe_video(
    path: Path,
    *,
    ffprobe_executable: str = "ffprobe",
    timeout_seconds: float = 30,
) -> VideoMetadata:
    """Read the video stream and container metadata with FFprobe."""
    path = path.resolve()
    _require_nonempty_file(path)

    command = [
        ffprobe_executable,
        "-v",
        "error",
        "-count_frames",
        "-show_entries",
        (
            "format=format_name,duration:"
            "stream=codec_type,codec_name,width,height,avg_frame_rate,"
            "r_frame_rate,nb_frames,nb_read_frames,duration"
        ),
        "-of",
        "json",
        str(path),
    ]
    try:
        result = subprocess.run(
            command,
            check=False,
            capture_output=True,
            text=True,
            timeout=timeout_seconds,
        )
    except FileNotFoundError as exc:
        raise VideoValidationError(
            f"FFprobe executable was not found: {ffprobe_executable}"
        ) from exc
    except subprocess.TimeoutExpired as exc:
        raise VideoValidationError(
            f"FFprobe timed out while inspecting {path}"
        ) from exc

    if result.returncode != 0:
        message = result.stderr.strip() or "FFprobe returned no error details."
        raise VideoValidationError(
            f"FFprobe failed for {path} (exit {result.returncode}): {message}"
        )

    try:
        payload: dict[str, Any] = json.loads(result.stdout)
        streams = payload["streams"]
        video_streams = [
            stream for stream in streams if stream.get("codec_type") == "video"
        ]
        if not video_streams:
            raise ValueError("no video stream")
        stream = video_streams[0]
        frame_rate_text = stream.get("avg_frame_rate") or stream.get("r_frame_rate")
        frame_rate = Fraction(frame_rate_text)
        frame_count_text = stream.get("nb_read_frames") or stream.get("nb_frames")
        frame_count = int(frame_count_text) if frame_count_text not in (None, "N/A") else 0
        format_info = payload["format"]
        duration_text = format_info.get("duration") or stream.get("duration")
        duration = float(duration_text)
        container = str(format_info["format_name"])
        codec = str(stream["codec_name"])
        width = int(stream["width"])
        height = int(stream["height"])
        audio_stream_count = sum(
            1 for item in streams if item.get("codec_type") == "audio"
        )
    except (KeyError, TypeError, ValueError, ZeroDivisionError) as exc:
        raise VideoValidationError(
            f"FFprobe returned incomplete or invalid video metadata for {path}: {exc}"
        ) from exc

    return VideoMetadata(
        path=path,
        codec=codec,
        width=width,
        height=height,
        frame_rate=frame_rate,
        duration_seconds=duration,
        frame_count=frame_count,
        container=container,
        size_bytes=path.stat().st_size,
        audio_stream_count=audio_stream_count,
    )


def validate_video(
    path: Path,
    *,
    expected_resolution: tuple[int, int] | None = None,
    expected_fps: int | None = None,
    minimum_duration: float = 0.1,
    maximum_duration: float = 180,
    require_h264: bool = True,
    require_mp4: bool = True,
    require_no_audio: bool = False,
) -> VideoMetadata:
    """Validate metadata and production constraints for a rendered video."""
    metadata = probe_video(path)
    problems: list[str] = []

    if metadata.frame_count <= 0:
        problems.append("video has no readable frames")
    if metadata.duration_seconds < minimum_duration:
        problems.append(f"duration is below {minimum_duration} seconds")
    if metadata.duration_seconds > maximum_duration:
        problems.append(f"duration exceeds {maximum_duration} seconds")
    if require_h264 and metadata.codec != "h264":
        problems.append(f"expected H.264 video, found {metadata.codec}")
    if require_mp4 and "mp4" not in metadata.container.split(","):
        problems.append(f"expected an MP4 container, found {metadata.container}")
    if not math.isclose(
        metadata.width / metadata.height, 16 / 9, rel_tol=0, abs_tol=0.001
    ):
        problems.append(
            f"expected 16:9 aspect ratio, found {metadata.width}:{metadata.height}"
        )
    if expected_resolution is not None:
        expected_width, expected_height = expected_resolution
        if (metadata.width, metadata.height) != (expected_width, expected_height):
            problems.append(
                f"expected {expected_width}x{expected_height}, "
                f"found {metadata.width}x{metadata.height}"
            )
    if expected_fps is not None and metadata.frame_rate != Fraction(expected_fps):
        problems.append(
            f"expected {expected_fps} FPS, found {metadata.frame_rate}"
        )
    if require_no_audio and metadata.audio_stream_count:
        problems.append("unexpected audio stream found")

    if problems:
        raise VideoValidationError(
            f"Video validation failed for {metadata.path}: " + "; ".join(problems)
        )
    return metadata


def verify_video_playable(
    path: Path,
    *,
    ffmpeg_executable: str = "ffmpeg",
    timeout_seconds: float = 180,
) -> None:
    """Decode the complete video with FFmpeg and fail on decode errors."""
    path = path.resolve()
    _require_nonempty_file(path)
    command = [
        ffmpeg_executable,
        "-hide_banner",
        "-v",
        "error",
        "-i",
        str(path),
        "-f",
        "null",
        "-",
    ]
    try:
        result = subprocess.run(
            command,
            check=False,
            capture_output=True,
            text=True,
            timeout=timeout_seconds,
        )
    except FileNotFoundError as exc:
        raise VideoValidationError(
            f"FFmpeg executable was not found: {ffmpeg_executable}"
        ) from exc
    except subprocess.TimeoutExpired as exc:
        raise VideoValidationError(
            f"FFmpeg timed out while decoding {path}"
        ) from exc

    if result.returncode != 0:
        message = result.stderr.strip() or "FFmpeg returned no error details."
        raise VideoValidationError(
            f"FFmpeg could not decode {path} (exit {result.returncode}): {message}"
        )
