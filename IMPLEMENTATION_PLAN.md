# Local Manim Studio Implementation Plan

## Phase 0 — Repository and environment audit

**Status:** Audited, documented, and rechecked after the user installed uv/Manim and initialized Git. No system software was installed by the assistant and no future-phase implementation was created.

**Repository baseline:** `AGENTS.md` and the existing `.github` instruction/prompt files were present; the requested top-level folders existed. `PRODUCT.md`, `ARCHITECTURE.md`, and this plan were blank and have now been populated. The workspace root now has `.git` on branch `main`, but no commits yet. The root has no `pyproject.toml`, `uv.lock`, README, source module, test, or renderable scene. A separate nested `manimation/` project exists with its own `.git`, `.venv`, `pyproject.toml`, `uv.lock`, `.python-version`, empty README, and a 56-byte starter `src/manimation/__init__.py`. Its project requires Python `>=3.15`; its venv uses Python 3.15.3 and contains Manim CE 0.22.1. Both Git repositories have no commits. This nested project is not the intended Local Manim Studio layout. It was not deleted because it currently contains the only installed Manim environment and lockfile, and removing it would discard that environment before the intended Python 3.12 environment has been established.

**Measured environment and recheck (2026-12-28):**

| Item | Result |
|---|---|
| OS | Windows 11 Pro, 64-bit, build 26300 |
| CPU | 12th Gen Intel Core i5-12400; 12 logical processors |
| System memory | 15.8 GiB reported |
| GPU | NVIDIA GeForce RTX 3060, 12,288 MiB, driver 617.14 |
| Python | Python 3.12.3 at `C:\Python312\python.exe` |
| uv | uv 0.14.0 at `C:\Users\Soniya\.local\bin\uv.exe` |
| Intended Python | Python 3.12.3 at `C:\Python312\python.exe`; Manim is not installed into this interpreter |
| Manim Community Edition | Manim CE 0.22.1 installed in `manimation/.venv`, using Python 3.15.3; its `manim.exe` works from that venv |
| Manim render | Temporary Cairo low-quality preview succeeded: 854x480, 15 FPS, H.264, 24 frames, 1.599674 seconds; FFprobe and a full FFmpeg decode succeeded. Temporary source and output were deleted. This verifies rendering only in the Python 3.15 nested environment, not the intended Python 3.12 environment or 1080p/30 FPS production settings. |
| FFmpeg | Available: `N-128198-g37515cfd87-20261029` |
| FFprobe | Available: same FFmpeg build |
| FFmpeg encoders | H.264 NVENC and OpenH264 listed; NVENC encode test succeeded |
| Video verification | Temporary 320x180, 30 FPS, 3-frame H.264 test passed FFprobe metadata inspection and FFmpeg decode; temporary file removed |
| Ollama | CLI installed, version 0.40.26; no running process/service and local API on `127.0.0.1:11434` unavailable |
| Ollama models | `OLLAMA_MODELS` is unset; default cache has no manifests. Required models are not installed in the configured default cache. |
| VS Code | 1.151.1, x64 |
| Git | 2.45.1.windows.1; workspace root is initialized on `main` with no commits. `manimation/` is a second, nested Git repository, also with no commits. |
| Python packages checked | Pillow present; Manim, Pydantic, OpenCV (`cv2`), and PyYAML absent from the selected Python |
| LaTeX | `latex`, `pdflatex`, and `xelatex` commands are present; their versions were not tested |
| MSYS2 / pkg-config | Not found |

**Manim feasibility:** A real preview render now succeeds with Manim CE 0.22.1 on Python 3.15.3, using Cairo and `Text`, and its MP4 passes FFprobe and FFmpeg decode. However, the application stack specifies Python 3.12. The current root Python 3.12 environment cannot import Manim, and the nested `manimation/` project pins Python 3.15. Therefore Phase 1 must establish the project environment at Python 3.12 and repeat preview and 1080p/30 FPS validation there. Do not treat the Python 3.15 render as proof that the required Python 3.12 environment is ready.

**Remaining prerequisites and PowerShell steps (not executed):**

1. uv is installed and verified. After Phase 1 approval, establish the Python 3.12 project at the workspace root and add only foundation dependencies:

   ```powershell
   Set-Location 'D:\sanjaya\local_manim_studio'
   uv init --bare --python 3.12
   uv add manim
   uv add --dev pytest ruff
   uv run manim --version
   ```

   The command above only initializes dependency metadata at the root; install and render verification still need to be done. Preserve `manimation/` until the root Python 3.12 environment is verified. Once that succeeds, the nested project is structurally redundant and can be removed if the user still wants it removed; its nested `.git` must not be accidentally merged as a submodule. If Python 3.12 dependency installation reports missing Cairo/Pango or compiler components, stop and follow the current Manim Community Windows installation guide for that specific error; do not install MSYS2 or build tools preemptively.

2. The workspace Git repository is initialized. Check status with `git status --short --branch`; it is empty of commits and current root content is untracked. The nested `manimation/.git` is a separate repository. Do not `git add` the nested environment as if it were normal source; decide how to remove or migrate that nested project after Phase 1's Python 3.12 environment has been verified.

3. Ollama remains installed but its local server is unavailable; the configured default cache still has no model manifests. Start the already-installed local service only when ready to check Phase 2 (separate PowerShell window):

   ```powershell
   ollama serve
   ```

   In another PowerShell window, verify the local API and list available models:

   ```powershell
   Invoke-RestMethod -Uri 'http://127.0.0.1:11434/api/tags'
   ollama list
   ```

   If the server responds, download the configured models while online and before offline production:

   ```powershell
   ollama pull qwen2.5-coder:7b
   ollama pull qwen2.5vl:3b
   ollama list
   ```

   Ollama startup was not attempted manually in either audit; the CLI's automatic startup attempt from `ollama list` timed out. If `ollama serve` also fails, diagnose that before trying another installation or changing system configuration.

4. FFmpeg and FFprobe are installed and passed a local synthetic-video encode/probe/decode check. No installation action is needed based on this audit.

5. Pydantic, PyYAML, and OpenCV are later-phase dependencies, not Phase 1 prerequisites. Do not install them yet. Pillow is present in the global Python but should only become a project dependency if a feature requires it.

## Phase 1 — Manim foundation

**Objective:** Establish a reproducible Python 3.12 project and demonstrate a real local Manim Community Edition animation and verified MP4. Do not implement the AI animation generator.

**Scope:** Add only project metadata/lock, minimal source needed for one deterministic smoke-test scene, and focused tests. Keep the scene small, independently renderable, and suitable for later regression testing. Do not scaffold future AI, planning, repair, or visual-QA modules.

### Phase 1 acceptance criteria

- [ ] `pyproject.toml` declares Python 3.12 and the minimum justified runtime/development dependencies; `uv.lock` exists and a clean `uv sync --locked` succeeds.
- [ ] `uv run manim --version` identifies Manim Community Edition, not ManimGL.
- [ ] A deterministic sample `Scene` uses actual progressive Manim animation and renders independently at preview quality with a zero exit status.
- [ ] The same sample renders at exactly 1920x1080, 16:9, and 30 FPS, using Cairo as the initial renderer.
- [ ] `ffprobe` confirms an H.264 MP4 stream, 1920x1080, 30/1 frame rate, positive duration/frame count, and no generated audio stream.
- [ ] A full FFmpeg decode of the final sample exits successfully; the output is present and non-empty.
- [ ] Focused pytest tests pass and Ruff reports no findings for changed Python files. Tests do not require Ollama, internet, or GPU.
- [ ] The phase report lists the exact commands and evidence. No claim of successful rendering is made without checking process exit and output metadata.
- [ ] No cloud AI, Docker, or unrelated dependencies are introduced. Stop for review after Phase 1; do not begin Phase 2 automatically.

**Known blocker before execution:** The root project does not have a Python 3.12 dependency environment. Manim is available and rendered successfully only from the nested Python 3.15 project. Do not remove `manimation/` until its Manim environment is no longer needed or has been replaced by a verified root Python 3.12 environment. FFmpeg has passed codec/decode checks.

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