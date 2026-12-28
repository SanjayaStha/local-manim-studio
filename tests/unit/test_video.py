import json
import subprocess
from fractions import Fraction
from pathlib import Path
from unittest.mock import patch

import pytest

from studio.video import (
    VideoValidationError,
    probe_video,
    validate_video,
    verify_video_playable,
)

VALID_PROBE = {
    "streams": [
        {
            "codec_type": "video",
            "codec_name": "h264",
            "width": 1920,
            "height": 1080,
            "avg_frame_rate": "30/1",
            "nb_read_frames": "45",
        }
    ],
    "format": {
        "format_name": "mov,mp4,m4a,3gp,3g2,mj2",
        "duration": "1.5",
    },
}


def _completed_probe(payload: dict[str, object] = VALID_PROBE) -> subprocess.CompletedProcess[str]:
    return subprocess.CompletedProcess(
        args=["ffprobe"],
        returncode=0,
        stdout=json.dumps(payload),
        stderr="",
    )


def test_probe_video_parses_mp4_metadata(tmp_path: Path) -> None:
    video = tmp_path / "sample.mp4"
    video.write_bytes(b"encoded video")

    with patch("studio.video.subprocess.run", return_value=_completed_probe()):
        metadata = probe_video(video)

    assert metadata.codec == "h264"
    assert (metadata.width, metadata.height) == (1920, 1080)
    assert metadata.frame_rate == Fraction(30)
    assert metadata.frame_count == 45
    assert metadata.duration_seconds == 1.5
    assert metadata.size_bytes > 0


def test_validate_video_accepts_final_render(tmp_path: Path) -> None:
    video = tmp_path / "sample.mp4"
    video.write_bytes(b"encoded video")

    with patch("studio.video.subprocess.run", return_value=_completed_probe()):
        metadata = validate_video(
            video,
            expected_resolution=(1920, 1080),
            expected_fps=30,
            minimum_duration=1,
            maximum_duration=60,
            require_no_audio=True,
        )

    assert metadata.path == video.resolve()


@pytest.mark.parametrize("file_contents", [None, b""])
def test_probe_video_rejects_missing_or_empty_file(
    tmp_path: Path, file_contents: bytes | None
) -> None:
    video = tmp_path / "missing.mp4"
    if file_contents is not None:
        video.write_bytes(file_contents)

    with pytest.raises(VideoValidationError):
        probe_video(video)


def test_validate_video_rejects_wrong_resolution(tmp_path: Path) -> None:
    video = tmp_path / "sample.mp4"
    video.write_bytes(b"encoded video")

    with (
        patch("studio.video.subprocess.run", return_value=_completed_probe()),
        pytest.raises(VideoValidationError, match="expected 1280x720"),
    ):
        validate_video(video, expected_resolution=(1280, 720))


def test_probe_video_reports_ffprobe_failure(tmp_path: Path) -> None:
    video = tmp_path / "sample.mp4"
    video.write_bytes(b"bad video")
    result = subprocess.CompletedProcess(
        args=["ffprobe"], returncode=1, stdout="", stderr="invalid data"
    )

    with (
        patch("studio.video.subprocess.run", return_value=result),
        pytest.raises(VideoValidationError, match="invalid data"),
    ):
        probe_video(video)


def test_verify_video_playable_reports_decode_failure(tmp_path: Path) -> None:
    video = tmp_path / "sample.mp4"
    video.write_bytes(b"encoded video")
    result = subprocess.CompletedProcess(
        args=["ffmpeg"], returncode=1, stdout="", stderr="decode failed"
    )

    with (
        patch("studio.video.subprocess.run", return_value=result),
        pytest.raises(VideoValidationError, match="decode failed"),
    ):
        verify_video_playable(video)
