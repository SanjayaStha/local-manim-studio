# Local Manim Studio

Local Manim Studio is being developed as an offline-first educational video tool. Phase 1 provides a Python 3.12 Manim Community Edition rendering foundation and a manually authored Java variable-assignment sample. It does not generate scenes with AI.

## Requirements

- Windows 11
- Python 3.12
- [uv](https://docs.astral.sh/uv/)
- FFmpeg and FFprobe available on `PATH`

## Setup

From the repository root in PowerShell:

```powershell
uv sync --locked
uv run --locked python --version
uv run --locked manim --version
ffmpeg -version
ffprobe -version
```

The committed `uv.lock` reproduces the Manim, pytest, and Ruff environment. Manim uses Cairo; FFmpeg and FFprobe must be installed separately on Windows.

## Render the sample

Render a low-quality preview:

```powershell
uv run --locked python -m studio.render --quality preview
```

Render the 1920x1080, 30 FPS production MP4:

```powershell
uv run --locked python -m studio.render --quality final
```

The manually authored scene is [projects/java-variable-assignment/scene.py](projects/java-variable-assignment/scene.py). Preview and final renders are stored separately beneath `projects/java-variable-assignment/renders/`. The command validates output metadata with FFprobe and checks that FFmpeg can decode the video. Source files are preserved.

## Tests and lint

```powershell
uv run --locked pytest
uv run --locked ruff check .
```

Tests use mocked process boundaries and do not require a live Ollama service, internet access, or a GPU.

## Troubleshooting

- If `uv sync --locked` reports a lock mismatch, do not remove `--locked` to hide it. Regenerate the lock deliberately with `uv lock --python 3.12`, then review the lockfile change.
- Ensure `ffmpeg` and `ffprobe` resolve in the same PowerShell session with `Get-Command ffmpeg, ffprobe`.
- Render failures include the Manim command output and non-zero exit status. Check that the selected Python is 3.12 with `uv run --locked python --version`.
- Generated files belong under the project `renders/` directory; the Manim source remains in `projects/java-variable-assignment/scene.py`.

## Scope

This phase does not implement Ollama integration, planning, storyboards, generated Manim code, visual QA, automatic repair, or final multi-scene video assembly.
