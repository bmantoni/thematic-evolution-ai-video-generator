# Project context

Snapshot: 2026-12-02. Intended for engineering and publishing agents. Consult the README and current source for authoritative implementation details; consult [development journal](development-journal.md) for research history.

## Objective

Create a local, storyboard-driven generative renderer for continuous psychedelic visual evolution, with controllable geometry, transformation velocity, palette and thematic progression. The longer-term creative goal is visuals synchronized with music. Synchronization itself is not yet established as implemented.

## Current architecture

V3 is the repository baseline; local V5 is the latest user-validated prototype (V4 adaptive denoise and V5 pan). Source integration must be verified separately. Python orchestrates a local ComfyUI FLUX.1-dev img2img API workflow (flux-fp16-image-to-image.json, FP8 runtime diffusion weights). Pillow handles camera transforms, blending and chroma correction. FFmpeg creates optional MP4 previews.

Per generated frame:
1. Apply affine zoom/rotation/pan (pan in V5) to the previous processed frame.
2. Run FLUX img2img with active storyboard settings.
3. Blend transformed input and generated output: mixed = (1 - blend) * transformed + blend * generated.
4. Apply optional YCbCr chroma histogram matching toward the active reference.
5. Save the corrected frame and feed it back into the next iteration.

The README documents persistent timeline settings and one-shot color_reference events (current/original). Supported controls include prompt, zoom, rotation, denoise, seed, seed_mode, feedback_blend, color_coherence, steps, cfg, sampler_name and scheduler. Timeline changes are steps; V4+ optionally regulates effective denoise with a nonlinear decay envelope. V5 adds persistent pan_x/pan_y, fractions of source dimensions per generated frame. See README for signs and boundary warnings.

Typical experimental baseline: 4 generation FPS, 24 output FPS, zoom 1.015, denoise 0.30, blend 0.50, coherence 0.80, random seed mode. This is a useful starting point, not a guarantee of stability.

Outputs include starter.png, plan.json, generated PNG frames, reference snapshots and optional preview.mp4. The preview repeats frames; local newer engines also support RIFE interpolation, storyboard archiving and requested/effective denoise logging.

## Workstreams

- Recursive FLUX renderer: primary development path. Stable zoom and qualitative thematic transitions demonstrated.
- Video-model research: earlier WAN camera-conditioned clip chaining exposed accumulated degradation. Retain as comparative research, not the primary architecture.
- Postprocessing: upscaling tested qualitatively; neural interpolation (RIFE) validated locally; it does not resolve semantic instability.
- Creative research: study visual techniques and aesthetic references to inform future experiments without assuming how other artists implement them.
- Publishing: document the engineering journey, capture authentic experiment evidence and eventually create a visually rich technical article for a separate personal site.

## Near-term priorities

Use the GitHub issue backlog as the task tracker. README-listed priorities include source integration, new-starter and palette validation (#14), long-duration validation, checkpoint/resume, expanded storyboard documentation and a visual preset gallery with a conceptual stability map. Verify current issue status before implementing.

Additional proposed publishing infrastructure (not implemented): a capture utility that creates compact web previews, contact sheets, comparison media and a manifest for selected experiments.

## Development and evidence conventions

- Preserve starter images, storyboards, plans, relevant commit identifiers and representative outputs for significant experiments.
- Record qualitative observations separately from hypotheses and quantitative measurements.
- Keep large renders and model weights outside Git. Commit only selected, appropriately licensed and publication-safe assets.
- Do not assume local uncommitted files are visible to remote agents.
- Update the journal at meaningful milestones; keep this context file concise and aligned with verified implementation.
- Do not delete existing work or publish new public-facing articles without explicit approval. Use reviewable changes and avoid overwriting concurrent edits.

## Publishing handoff

The proposed workflow uses ChatGPT for design discussion and editorial direction, GitHub as shared durable context, and local Codex sessions for implementation, media preparation and site editing. A separate Jekyll/GitHub Pages repository is proposed, not yet created as part of this work.

The article should preserve the author's creative intent and experimental reasoning, including unsuccessful approaches. Use real screenshots and clips with accurate captions. Never invent experimental results, performance figures or media paths. Human editorial approval precedes publication.
