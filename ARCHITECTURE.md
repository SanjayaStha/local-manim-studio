# Local Manim Studio Architecture

## Status and boundaries

This is the proposed long-term architecture, with the Phase 1 renderer and Phase 2 local Ollama foundation implemented. The root project targets Python 3.12 with Manim CE 0.22.1. A manual Java variable-assignment scene renders via Cairo through `studio.render`; `studio.video` validates FFprobe metadata and FFmpeg decoding. Phase 2 adds validated local Ollama configuration, text/vision requests, role routing, structured response validation, prompt templates, and `studio.cli doctor`. Planning, orchestration, scene generation, visual QA, repair, and assembly remain future phases. The disposable nested `manimation/` test project was removed after the root environment was verified.

The application is a local Python CLI. It uses filesystem artifacts and JSON/YAML/Markdown; it does not introduce a database, web frontend, Docker, cloud inference, or synthetic speech.

## Production flow

```text
Topic
  -> planning and learning objectives
  -> validated storyboard (Pydantic + JSON Schema)
  -> narration Markdown
  -> independent Manim scene source files
  -> per-scene preview/final renders
  -> technical QA + geometry checks + local Ollama vision QA
  -> bounded, versioned repairs and re-checks
  -> ordered FFmpeg assembly
  -> MP4 + narration + storyboard + QA/export artifacts
```

The storyboard is the source of truth for scene content, order, learning objective, timing estimates, visual states, animation steps, narration references, and QA assertions. Invalid storyboards must stop code generation.

### Phase 1 rendering path

The retained sample source is `projects/java-variable-assignment/scene.py`. `python -m studio.render --quality preview` uses Manim's Cairo renderer with a low-quality 864x486, 15 FPS preset. `python -m studio.render --quality final` uses Cairo at 1920x1080, 30 FPS. Each quality writes to a separate directory under `projects/java-variable-assignment/renders/`, then requires FFprobe metadata validation and a complete FFmpeg decode before reporting success. Render subprocesses use argument lists, a bounded timeout, and explicit error reporting.

### Phase 2 local AI path

`config/model_config.yaml` defines the local endpoint, request/connect timeouts, retry policy, required model roles, and sequential runtime policy. `LOCAL_MANIM_OLLAMA_BASE_URL` may override the endpoint but Pydantic validation only permits loopback HTTP. The HTTPX client disables environment proxies and contacts only that validated endpoint; there are no provider alternatives or model-pull operations.

`studio.ai.ollama_client` exposes local model discovery, non-streaming text generation, and base64-encoded local image analysis. `studio.ai.model_router` maps planner/coder/vision roles and checks installed tags before inference. `studio.ai.response_validator` parses bounded JSON and optionally validates it with a caller-provided Pydantic model. `studio.ai.prompt_manager` loads bounded Markdown templates with explicit substitutions. These are infrastructure interfaces only; they do not plan lessons or generate storyboards or Manim source.

`python -m studio.cli doctor` checks Python/configuration, the local Ollama endpoint and configured tags, Manim, FFmpeg, and FFprobe. Tag availability is not represented as a successful inference; the explicitly marked integration test performs real text and image inference against local models.

## Component responsibilities

| Component | Responsibility |
|---|---|
| CLI | Validate arguments, expose workflow commands, return meaningful exit codes, and present project status. It delegates work rather than containing service logic. |
| Orchestrator | Coordinate workflow and persist project state; do not duplicate planning, rendering, QA, or assembly business logic. |
| AI integration | Call only the configurable local Ollama endpoint; handle timeouts, connection failures, structured output validation, and image input for vision QA. |
| Planning | Analyze a topic, create a problem-first lesson plan, validate storyboard data, and create narration text that corresponds to each scene. |
| Animation | Convert only validated storyboard data into independent Manim CE scene files and render scenes with explicit quality settings. |
| Visual QA | Check output metadata and decode, inspect frames and layout heuristics, and request structured evidence-backed inspection from the local vision model. |
| Repair | Classify defects, version source changes, cap attempts at three per scene/defect, and require manual review when unresolved. |
| Assembly | Validate scenes, maintain order and compatible output settings, assemble with FFmpeg, and verify final metadata and readability. |
| Utilities | Shared path-safe project file handling, logging, configuration, and validation; avoid cross-cutting business logic. |
| Component/style library | Reusable visual components and semantic colors, typography, and layouts used across scenes. |

### Persisted project states

The orchestrator should persist transitions such as `CREATED`, `PLANNING`, `STORYBOARD_READY`, `GENERATING`, `RENDERING`, `VISUAL_QA`, `REPAIR_REQUIRED`, `APPROVED`, `ASSEMBLING`, `COMPLETED`, and `FAILED`. State and artifact versions must survive process restarts; an in-memory state alone is insufficient.

### Local AI boundary

- The default Ollama base URL is `http://localhost:11434`; it is configurable in `config/model_config.yaml` or through `LOCAL_MANIM_OLLAMA_BASE_URL`.
- Planner/coder use configurable `qwen2.5-coder:7b` defaults; vision uses configurable `qwen2.5vl:3b`. Model tags are checked through the local tags API and are never downloaded automatically.
- The client distinguishes connection, timeout, HTTP, malformed response, and missing-model failures. Required/optional model tags are reported as FAIL/WARN by the doctor.
- Never silently fall back to a hosted model. Production AI must not access the internet.
- Run coding and vision inference sequentially by default to fit available memory; model unloading after every request is disabled by default.

## Proposed project structure

Long-term target only. Do not create the listed implementation modules as empty placeholders; add files with their feature and tests.

```text
local-manim-studio/
├── AGENTS.md
├── PRODUCT.md
├── ARCHITECTURE.md
├── IMPLEMENTATION_PLAN.md
├── README.md
├── pyproject.toml
├── uv.lock
├── config/
│   ├── settings.yaml
│   ├── model_config.yaml
│   ├── animation_style.yaml
│   └── quality_rules.yaml
├── studio/
│   ├── __init__.py
│   ├── cli.py
│   ├── orchestrator.py
│   ├── ai/
│   │   ├── __init__.py
│   │   ├── ollama_client.py
│   │   ├── model_router.py
│   │   ├── prompt_manager.py
│   │   └── response_validator.py
│   ├── planning/
│   │   ├── __init__.py
│   │   ├── topic_analyzer.py
│   │   ├── lesson_planner.py
│   │   ├── storyboard_generator.py
│   │   └── narration_generator.py
│   ├── animation/
│   │   ├── __init__.py
│   │   ├── code_generator.py
│   │   ├── scene_builder.py
│   │   ├── component_registry.py
│   │   └── renderer.py
│   ├── visual_qa/
│   │   ├── __init__.py
│   │   ├── frame_extractor.py
│   │   ├── contact_sheet.py
│   │   ├── geometry_checks.py
│   │   ├── vision_inspector.py
│   │   └── qa_report.py
│   ├── repair/
│   │   ├── __init__.py
│   │   ├── error_classifier.py
│   │   ├── repair_planner.py
│   │   ├── repair_executor.py
│   │   └── retry_manager.py
│   ├── assembly/
│   │   ├── __init__.py
│   │   ├── video_assembler.py
│   │   └── export_manager.py
│   └── utils/
│       ├── __init__.py
│       ├── file_manager.py
│       ├── logging.py
│       └── validators.py
├── library/
│   ├── components/
│   │   ├── code_panel.py
│   │   ├── memory_diagram.py
│   │   ├── array_visual.py
│   │   ├── pointer_visual.py
│   │   ├── stack_frame.py
│   │   ├── tree_visual.py
│   │   ├── graph_visual.py
│   │   ├── flow_diagram.py
│   │   └── variable_tracker.py
│   └── styles/
│       ├── colors.py
│       ├── typography.py
│       └── layouts.py
├── templates/
│   ├── storyboard.schema.json
│   ├── scene_template.py
│   └── prompts/
│       ├── planner.md
│       ├── storyboard.md
│       ├── narration.md
│       ├── code_generator.md
│       ├── visual_qa.md
│       └── repair.md
├── projects/
├── tests/
│   ├── unit/
│   ├── integration/
│   ├── rendering/
│   └── visual_qa/
└── scripts/
    ├── setup.ps1
    ├── verify_environment.ps1
    └── clean_renders.ps1
```

Each generated project should contain a manifest/state file plus `planning/`, `scenes/`, `renders/previews/`, `renders/scene_videos/`, `quality/`, and `output/`. Preserve approved source and prior repair versions; cleanup must not remove source or final deliverables.

## Configuration and dependencies

- Keep model names, local endpoint, timeouts, output settings, style, and QA rules explicit in configuration.
- Use `pyproject.toml` and `uv.lock` for reproducible Python dependencies.
- Add dependencies only when the implementation phase needs them: Manim and test/lint tools for the foundation; Ollama HTTP support for integration; Pydantic/JSON Schema/YAML for structured planning/config; Pillow/OpenCV for image/frame work.
- Use pytest and Ruff as development tools. Unit tests must not require a live model, internet, or GPU; integration tests that need Manim or Ollama must be explicitly marked.
- Keep the initial renderer on Manim Community Edition's Cairo renderer. Do not assume Cairo rendering uses the NVIDIA GPU.

## Execution safety and quality gates

- Treat generated Python as untrusted. Execute via subprocess argument lists, explicit project working directory, timeouts, and restricted inputs; do not claim this is a complete security sandbox.
- Validate project paths and FFmpeg arguments; prevent writes outside the project root.
- Preserve every source revision and repair decision. Never approve a failed or unchecked scene.
- Technical QA checks exit status, file existence/size, codec, resolution, frame rate, duration, frame count, and decodability.
- Geometry heuristics are warnings, not proof. Vision QA uses sampled frames and the storyboard and returns structured issues with severity and evidence.
- Assembly proceeds only from approved scenes and verifies the final MP4 after writing.

## Resource assumptions

The target machine has an i5-12400, RTX 3060 12 GB, and about 16 GB system memory. Keep model use sequential by default, avoid unnecessary concurrent rendering, and process frames in batches. GPU encoder availability does not imply GPU-accelerated Cairo rendering.