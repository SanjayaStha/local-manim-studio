# Local Manim Studio

Local Manim Studio is being developed as an offline-first educational video tool. Phase 1 provides a Python 3.12 Manim Community Edition rendering foundation and a manually authored Java variable-assignment sample. Phase 2 adds local Ollama client infrastructure; educational content is not generated with AI yet.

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

The committed `uv.lock` reproduces the Manim, Ollama-client, validation, pytest, and Ruff environment. Manim uses Cairo; FFmpeg and FFprobe must be installed separately on Windows.

## Local Ollama

Phase 2 adds local-only text and image requests. The configuration is in
[config/model_config.yaml](config/model_config.yaml):

- Endpoint: `http://localhost:11434`
- `planner` and `coder`: `qwen2.5-coder:7b`
- `vision`: `qwen2.5vl:3b`
- Model tags are configurable; no model is downloaded automatically.

Set `LOCAL_MANIM_OLLAMA_BASE_URL` to override the endpoint, but it must remain
an HTTP loopback address (`localhost`, `127.0.0.1`, or `::1`) with an explicit
port. The client ignores proxy environment variables, uses no cloud provider,
and does not fall back if Ollama or a model is unavailable.

Run the environment doctor:

```powershell
uv run --locked python -m studio.cli doctor
```

The doctor reports Python/configuration validity, Ollama availability and
configured model tags, Manim, FFmpeg, and FFprobe. A missing required model is
a failure; a missing optional model is a warning. A tag check confirms
installation, not inference quality.

Run deterministic mocked unit tests and the explicit real-model integration
test separately:

```powershell
uv run --locked pytest
uv run --locked pytest -m integration
```

The integration test makes actual local text and image requests and skips if
Ollama or either required model is unavailable. Download models before an
offline session. The configured request timeout is 180 seconds (10 seconds to
connect), with two bounded retries; inference requests are serialized by
default and models are not unloaded after each request.

Reusable response parsing, Pydantic validation, and prompt-template loading
are available as infrastructure only. Educational planning, storyboard
generation, and code generation remain out of scope.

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

Unit tests mock HTTP and process boundaries and do not require Ollama, internet
access, or a GPU. Only the marked integration test needs the local service and
installed models; it never accesses a cloud API.

## Troubleshooting

- If `uv sync --locked` reports a lock mismatch, do not remove `--locked` to hide it. Regenerate the lock deliberately with `uv lock --python 3.12`, then review the lockfile change.
- Ensure `ffmpeg` and `ffprobe` resolve in the same PowerShell session with `Get-Command ffmpeg, ffprobe`.
- Render failures include the Manim command output and non-zero exit status. Check that the selected Python is 3.12 with `uv run --locked python --version`.
- If `doctor` reports Ollama unavailable, start or check the local Ollama service and verify `http://localhost:11434/api/tags`. Do not change the endpoint to a hosted service.
- If a model tag is missing, install that model locally before offline production. Runtime code never pulls models or selects a substitute.
- Adjust `timeout_seconds`, `connect_timeout_seconds`, `max_retries`, or `retry_delay_seconds` in `config/model_config.yaml` for the local machine; retries never switch provider.
- Generated files belong under the project `renders/` directory; the Manim source remains in `projects/java-variable-assignment/scene.py`.

## Scope

Phase 2 adds only Ollama client infrastructure. Topic analysis, planning, storyboards, narration generation, generated Manim code, visual QA, automatic repair, and final multi-scene video assembly remain unimplemented.
