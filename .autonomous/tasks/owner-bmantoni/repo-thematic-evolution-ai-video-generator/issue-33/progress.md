# bmantoni/thematic-evolution-ai-video-generator #33

**IMPLEMENTING** · Revision 12 · 2026-12-14T23:32:22.698143+00:00

Branch task/issue-33 · PR 34

Latest activity — verify

Next — Prepare the pinned Modal image and review model provisioning before remote work.

## Original request

Prove a one-second recursive FLUX storyboard render on Modal from GitHub Actions  Parent #24. Proving task for bmantoni/autonomous-engineering#17. Keep the implementation in the visualizer. Use the existing engine, repository seed1.png and a fixed seed. No interpolation, modulation, public endpoint or production hosting.  ## Acceptance criteria - [ ] Verify the one-second 1024x576 storyboard locally and on a GitHub runner with four recursive generation steps and a 24 FPS H.264 preview. - [ ] Prepare a pinned headless ComfyUI image and verify a remote Modal image build separately from GPU startup. - [ ] Verify CUDA, ComfyUI readiness and four required model files in visualizer-dev, then complete a real four-frame FLUX render. - [ ] Commit job-specific output separately from model weights, retrieve the MP4 via authenticated Volume access and verify decoding, 24 frames, FPS, dimensions and duration. - [ ] Publish bounded review artifacts with storyboard, manifest, sanitized logs and cleanup instructions. Link each result in the draft and tracker for owner review.  ## Authorization Intake and local preparation only. Require explicit owner authorization for paid workers, model transfer, remote build, deployment and GPU execution. Enforce timeouts, spend bounds, one active job, no automatic paid retries and no privileged execution of untrusted PR code. Never publish credentials or weights.

## Acceptance criteria

1. Verify the one-second 1024x576 storyboard locally and on a GitHub runner with four recursive generation steps and a 24 FPS H.264 preview.
2. Prepare a pinned headless ComfyUI image and verify a remote Modal image build separately from GPU startup.
3. Verify CUDA, ComfyUI readiness and four required model files in visualizer-dev, then complete a real four-frame FLUX render.
4. Commit job-specific output separately from model weights, retrieve the MP4 via authenticated Volume access and verify decoding, 24 frames, FPS, dimensions and duration.
5. Publish bounded review artifacts with storyboard, manifest, sanitized logs and cleanup instructions. Link each result in the draft and tracker for owner review.

## Milestones

| # | Work | Criterion | Status | Evidence |
| --- | --- | --- | --- | --- |
| 1 | Offline renderer and MP4 checks on local and hosted runners | 1 | VERIFIED | implement — samples/modal_smoke.json, verify_smoke.py and isolated PR job. No Modal credentials. · test — Local fake ComfyUI, real FFmpeg. Two tests passed including 24 decoded 1024x576 frames and corrupt preview rejection. · verify — https://github.com/bmantoni/thematic-evolution-ai-video-generator/actions/runs/49420104627 passed both tests. Simulated inference, actual H.264 encode and decode. Local regression suite passed 35 tests using standard Windows temp paths. |
| 2 | Package headless ComfyUI and verify remote image build | 2 | PLANNED |  |
| 3 | Verify CUDA, model inventory and ComfyUI readiness | 3 | PLANNED |  |
| 4 | Render four real recursive FLUX frames | 3 | PLANNED |  |
| 5 | Synchronize, retrieve and independently decode the output | 4 | PLANNED |  |
| 6 | Publish bounded evidence and cleanup instructions | 5 | PLANNED |  |

## Decisions
