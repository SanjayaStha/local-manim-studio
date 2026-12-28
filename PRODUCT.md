# Local Manim Studio

## Product purpose

Local Manim Studio is a Windows desktop development tool for creating short, educational programming and computer-science videos with Manim Community Edition. It turns a topic into a lesson plan, a validated scene-by-scene storyboard, a separate narration script, animated scenes, and a reviewed MP4.

The product prioritizes correct, understandable visual explanations over animation volume or generation speed. Generated videos must teach through progressive animation rather than static slides.

## Intended users and topics

- The creator is the initial operator and records their own voiceover.
- The audience is beginner to intermediate learners.
- Initial topic areas include Java and Python, object-oriented programming, data structures, algorithms, operating systems, databases, networks, software engineering, mathematics, and computer-science concepts.
- Target duration is 2–5 minutes per finished lesson.

## Local production requirements

- Production runs on Windows 11 with Python 3.12, Manim Community Edition, and FFmpeg.
- All runtime AI inference uses local Ollama models. The default text/code model is `qwen2.5-coder:7b` and the default visual-inspection model is `qwen2.5vl:3b`; both identifiers must remain configurable.
- Models must be present locally before offline production. A missing Ollama service or model is an explicit error, never a reason to use a cloud provider.
- GitHub Copilot is a development assistant only. The product must not depend on Copilot.
- No cloud AI APIs, uploads, remote rendering, Docker, database, or frontend framework are part of the initial product.
- No synthetic narration is generated. The product creates a human-recordable narration document.

## User workflow

1. Enter a topic and audience level.
2. Produce an explanation and lesson plan with explicit learning objectives.
3. Generate and validate a storyboard before generating scene code.
4. Generate a separate narration Markdown file.
5. Generate and render independent Manim scenes, first as previews.
6. Run technical, geometric, and local-vision quality checks against the storyboard.
7. Repair only identified defects, preserve prior versions, and re-run checks.
8. Assemble approved scenes and export the final video and supporting project artifacts.

The CLI is the initial user interface. The workflow must be restartable from persisted project state and must retain individual scene sources and renders.

## Deliverables

- `final_video.mp4`, 1920x1080, 16:9, 30 FPS, initially without generated audio.
- `narration.md`, for the creator to record.
- `storyboard.json`, validated against the application model and a portable JSON Schema.
- Per-scene Manim source and rendered video.
- Technical and visual QA reports, export metadata, and repair history.

## Visual and educational quality

- Explain one learning objective per scene and connect every scene to a lesson objective.
- Introduce a problem, develop the concept progressively, and conclude with a clear result.
- Validate technical claims and code examples; do not invent programming behavior.
- Keep type, code, diagrams, margins, semantic colors, and transitions consistent and readable at 1080p.
- Establish an original visual identity. Do not copy another creator's branding, assets, or exact sequences.

## Current project status

Phase 0 documented the product and proposed architecture. Phase 1 provides a Python 3.12 project, a manually authored Java variable-assignment Manim scene, preview/final rendering commands, FFprobe/FFmpeg validation, and focused tests. Phase 2 adds validated local Ollama configuration and text/vision client infrastructure, role routing, structured response validation, prompt templates, and an environment doctor. It does not yet implement educational planning, storyboard generation, narration, generated Manim scenes, visual QA, repair, or video assembly.