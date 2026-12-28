# Local Manim Studio Implementation Plan

## Phase 0 — Repository and environment audit

**Status:** Phase 0 audit/documentation completed. Its environment checks found Windows 11, Python/uv, Manim, FFmpeg/FFprobe, and both requested local Ollama models. Phase 1 has since been approved and implemented as documented below; no system-wide software or settings were changed. The model config and Ollama client remain deferred.

**Repository state:** The root Git repository is initialized on `main`. Root `pyproject.toml`, `uv.lock`, and `.python-version` target Python 3.12. `.venv/` contains the local environment and is excluded by its own `.gitignore`. Phase 1 added a README, one manually authored scene, a small render CLI, video validation helpers, and focused unit tests. The `manimation/` test-only project was removed; its name remains in the root `.gitignore`.

**Measured environment and recheck (2026-12-28):**

| Item | Result |
|---|---|
| OS | Windows 11 Pro, 64-bit, build 26300 |
| CPU | 12th Gen Intel Core i5-12400; 12 logical processors |
| System memory | 15.8 GiB reported |
| GPU | NVIDIA GeForce RTX 3060, 12,288 MiB, driver 617.14 |
| Python | Python 3.12.3 at `C:\Python312\python.exe` |
| uv | uv 0.14.0 at `C:\Users\Soniya\.local\bin\uv.exe` |
| Project Python | Root `.python-version` pins Python 3.12; `uv run --locked python --version` reports 3.12.3 |
| uv project | `pyproject.toml` requires `>=3.12,<3.13`; `uv.lock` regenerated and `uv sync --locked` passed |
| Manim Community Edition | Manim CE 0.22.1 installed in the root `.venv` |
| Development tools | pytest 9.2.0 and Ruff 0.17.8 installed in the root `.venv` |
| Manim preview render | Retained Java variable scene rendered at 864x486, 15 FPS; non-empty H.264 MP4 validated |
| Manim final render | Retained Java variable scene rendered at 1920x1080, 30/1 FPS, H.264, 180 frames, 6 seconds, no audio stream; FFprobe and full FFmpeg decode succeeded |
| FFmpeg | Available: `N-128198-g37515cfd87-20261029` |
| FFprobe | Available: same FFmpeg build |
| FFmpeg encoders | H.264 NVENC and OpenH264 listed; NVENC encode test succeeded |
| Video verification | Temporary 320x180, 30 FPS, 3-frame H.264 test passed FFprobe metadata inspection and FFmpeg decode; temporary file removed |
| Ollama | CLI 0.40.26 installed; Ollama and Ollama app processes running; local API at `127.0.0.1:11434` reachable |
| Ollama models | `/api/tags` lists `qwen2.5-coder:7b` and `qwen2.5vl:3b`; `/api/show` confirms their model metadata |
| Ollama inference | Sequential local `/api/generate` requests returned `READY` for both models; a local image request to `qwen2.5vl:3b` correctly identified a red square |
| VS Code | 1.151.1, x64 |
| Git | 2.45.1.windows.1; workspace root is initialized on `main` with no commits. Nested test repository removed. |
| Python packages checked | Manim, pytest, and Ruff are in the root project environment. Pydantic, OpenCV (`cv2`), and PyYAML are not installed; these are later-phase dependencies. |
| LaTeX | `latex`, `pdflatex`, and `xelatex` commands are present; their versions were not tested |
| MSYS2 / pkg-config | Not found |

**Manim feasibility:** Verified in the root Python 3.12.3 environment. Manim CE 0.22.1 rendered the retained Java assignment scene with Cairo in preview and final qualities. The render CLI validates resolution, frame rate, aspect ratio, duration, H.264/MP4 metadata, audio absence, and complete FFmpeg decode.

**Phase 0 model verification:** Both models are installed and usable through the local Ollama API. No additional models were downloaded. Model IDs remain configuration values in the proposed design; `config/model_config.yaml` and the Ollama client do not exist yet and belong to the Ollama integration phase.

**Remaining environment prerequisites and PowerShell steps:**

1. The root Python 3.12 project is initialized and `uv sync --locked` passes. Verify it with:

   ```powershell
   Set-Location 'D:\sanjaya\local_manim_studio'
   uv run --locked python --version
   uv run --locked manim --version
   ```

2. FFmpeg and FFprobe are installed and passed local encode/probe/decode checks. No installation action is needed based on this audit.

3. Pydantic, PyYAML, and OpenCV are later-phase dependencies, not Phase 1 prerequisites. Do not install them yet. Pillow is included transitively with Manim in the project environment.

## Phase 1 — Manim foundation

**Objective:** Establish a reproducible Python 3.12 project and demonstrate a real local Manim Community Edition animation and verified MP4. Do not implement the AI animation generator.

**Implemented scope:** Added pinned project metadata/lock, one manually authored Java assignment scene, a small preview/final render CLI, video metadata/decode validation, focused unit tests, and setup/usage documentation. No AI, planning, storyboard, repair, or visual-QA modules were added.

### Phase 1 acceptance criteria

- [x] `pyproject.toml` declares Python 3.12 and constrained runtime/development dependencies; `uv.lock` exists and `uv sync --locked` succeeds.
- [x] `uv run --locked manim --version` identifies Manim Community Edition 0.22.1.
- [x] The retained Java variable assignment scene uses progressive Manim animation and renders at preview quality.
- [x] The same scene renders at exactly 1920x1080, 16:9, and 30 FPS using Cairo.
- [x] The render CLI validates MP4/H.264, dimensions, aspect ratio, frame rate, duration, frame count, file size, and audio absence with FFprobe.
- [x] The render CLI performs a full FFmpeg decode and reports process failures explicitly.
- [x] Focused pytest tests pass and Ruff reports no findings. Tests do not require Ollama, internet, or GPU.
- [x] The report records executed commands and evidence; render claims include checked process exit and output metadata.
- [x] No cloud AI, Docker, or unrelated dependencies were introduced.

**Phase 1 status:** Complete. Commands are documented in `README.md`. The retained final output is `projects/java-variable-assignment/renders/final/videos/scene/1080p30/JavaVariableAssignment.mp4`; preview output is under `projects/java-variable-assignment/renders/previews/`. Unit tests: 14 passed. Ruff: all checks passed. Do not proceed to Phase 2 without explicit approval.

## Remaining phases

| Phase | Deliverable | Exit criterion |
|---|---|---|
| 2. Ollama integration | Local client, configurable models/timeouts, structured response validation, environment doctor | Local Ollama generates a structured response that validates; connection/model failures are explicit and no cloud fallback exists. |
| 3. Educational planning | Topic analysis, problem-first lesson plan, storyboard models/schema/generation, narration document | Java recursion produces a technically reviewed, validated storyboard and aligned narration. |
| 4. Manim generation | Storyboard-driven independent scene generation, reusable visual components, scene rendering and assembly foundation | A short Java recursion animation is generated as ordered scenes from a validated storyboard. |
| 5. Visual QA | Frame extraction/contact sheets, technical checks, geometric heuristics, Ollama vision inspection and reports | Rendered scenes have structured, evidence-backed inspection results tied to storyboard objectives. |
| 6. Automatic repair | Defect classification, bounded versioned repair/retry, affected-scene rerender and reinspection | A deliberately defective scene is detected, repaired, and re-inspected successfully within the retry limit. |
| 7. End-to-end production | Orchestration, supported CLI workflow, final export, regression tests and user documentation | A topic becomes a complete local educational MP4 with narration and supporting project artifacts, without external AI inference. |

Each phase is implemented and reported independently. Wait for explicit approval before starting the next phase.

## Phase 2+ dependency policy

Add packages at the phase that uses them: local HTTP/client support for Ollama; Pydantic, JSON Schema, and PyYAML for planning/configuration; Pillow/OpenCV for frame and image analysis. Keep pytest and Ruff as development tools. Do not add a database, frontend framework, agent framework, synthetic-voice dependency, or cloud client.