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
| Python packages checked | At the Phase 0 audit, Manim, pytest, and Ruff were in the root project environment; Pydantic, OpenCV (`cv2`), and PyYAML were absent. Phase 2 has since added Pydantic and PyYAML; OpenCV remains deferred. |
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

3. OpenCV remains a later-phase dependency. Phase 2 added Pydantic and PyYAML for configuration/response validation; Pillow remains included transitively with Manim.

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

**Phase 1 status:** Complete before Phase 2 approval. The retained final output is `projects/java-variable-assignment/renders/final/videos/scene/1080p30/JavaVariableAssignment.mp4`; preview output is under `projects/java-variable-assignment/renders/previews/`. Phase 1 had 14 passing unit tests and clean Ruff checks.

## Phase 2 — Local AI foundation

**Status:** Implemented and verified. Phase 2 adds only the local Ollama client infrastructure; no educational planning or content generation was started.

**Implemented:** Validated loopback-only YAML configuration with an endpoint environment override; configurable text/vision model tags; a timeout/retry-aware HTTPX Ollama client; local model discovery; text and base64 image requests; role and modality enforcement; bounded JSON/Pydantic response validation; safe Markdown prompt templates; and the `studio.cli doctor` command. The client does not use proxies, cloud services, automatic downloads, or provider fallback.

**Verification:** `uv sync --locked` and `uv run --locked python -m studio.cli doctor` passed. The default suite reports 70 passed and 1 integration test deselected; the explicit local integration suite reports 1 passed and 70 deselected. The integration test generated a structured text response accepted by a Pydantic model and received a response identifying a locally supplied red square. Ruff reported no findings.

**Dependencies added:** HTTPX 0.29.0, Pydantic 2.14.4, and PyYAML 6.0.5, constrained in `pyproject.toml` and pinned by `uv.lock`.

### Phase 2 acceptance criteria

- [x] YAML configuration loads and Pydantic rejects invalid endpoints, role types, and unknown fields.
- [x] The client connects only to loopback HTTP; local endpoint override is supported.
- [x] Both configured model tags are detected through the local Ollama API.
- [x] Planner and coder resolve to configured text models.
- [x] Vision resolves to the configured vision model.
- [x] Actual text inference succeeded with `qwen2.5-coder:7b`.
- [x] Actual image inference succeeded with `qwen2.5vl:3b`.
- [x] Actual model JSON output parsed and validated against a Pydantic model; unit tests cover malformed, incomplete, fenced, oversized, and schema-invalid responses.
- [x] Prompt template loading, substitutions, missing/empty values, and path validation are tested.
- [x] HTTP errors, connection errors, timeouts, retry limits, and malformed API responses are tested.
- [x] Cloud fallback is rejected by configuration; runtime has no alternate provider or model-download path.
- [x] Phase 1 regression tests pass in the default suite.
- [x] Unit and local integration tests pass; the integration test is separately marked.
- [x] README, architecture, and implementation plan document only implemented functionality.

### Phase 2 boundaries

- Prompt templates are generic infrastructure only. Topic analysis, lesson planning, storyboard/narration generation, Manim code generation, visual QA, repair, and assembly remain deferred.
- `doctor` distinguishes service availability, installed model tags, and required versus optional tags. It does not claim that a model works from a tag alone; real inference is exercised by the explicit integration suite.
- Integration tests are marked `integration` and use only the local Ollama endpoint. They skip only when the local service or required local model tags are unavailable.

## Remaining phases

| Phase | Deliverable | Exit criterion |
|---|---|---|
| 3. Educational planning | Topic analysis, problem-first lesson plan, storyboard models/schema/generation, narration document | Java recursion produces a technically reviewed, validated storyboard and aligned narration. |
| 4. Manim generation | Storyboard-driven independent scene generation, reusable visual components, scene rendering and assembly foundation | A short Java recursion animation is generated as ordered scenes from a validated storyboard. |
| 5. Visual QA | Frame extraction/contact sheets, technical checks, geometric heuristics, Ollama vision inspection and reports | Rendered scenes have structured, evidence-backed inspection results tied to storyboard objectives. |
| 6. Automatic repair | Defect classification, bounded versioned repair/retry, affected-scene rerender and reinspection | A deliberately defective scene is detected, repaired, and re-inspected successfully within the retry limit. |
| 7. End-to-end production | Orchestration, supported CLI workflow, final export, regression tests and user documentation | A topic becomes a complete local educational MP4 with narration and supporting project artifacts, without external AI inference. |

Each phase is implemented and reported independently. Wait for explicit approval before starting the next phase.

## Future dependency policy

Add packages only when needed: JSON Schema for portable storyboard validation and Pillow/OpenCV for frame and image analysis. Keep pytest and Ruff as development tools. Do not add a database, frontend framework, agent framework, synthetic-voice dependency, or cloud client.