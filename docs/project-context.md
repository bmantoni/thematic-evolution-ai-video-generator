# Project context

Snapshot: 2026-12-16. Intended for engineering and publishing agents. Consult the README and current source for authoritative implementation details; consult [development journal](development-journal.md) for research history.

## Objective

Create a local, storyboard-driven generative renderer for continuous psychedelic visual evolution, with controllable geometry, transformation velocity, palette and thematic progression. A unified version-2 storyboard can author world-building and musical expression together. Rendering and modulation remain independent passes.

## Current architecture

The current repository renderer is chain_flux.py, with adaptive denoise, pan and integrated RIFE interpolation. Python orchestrates a local ComfyUI FLUX.1-dev img2img API workflow (flux-fp16-image-to-image.json, FP8 runtime diffusion weights). Pillow handles camera transforms, blending and chroma correction. FFmpeg creates optional MP4 previews.

Per generated frame:
1. Apply affine zoom/rotation/pan to the previous processed frame.
2. Run FLUX img2img with active storyboard settings.
3. Blend transformed input and generated output: mixed = (1 - blend) * transformed + blend * generated.
4. Apply optional YCbCr chroma histogram matching toward the active reference.
5. Save the corrected frame and feed it back into the next iteration.

The README documents persistent timeline settings and one-shot color_reference events (current/original). Supported controls include prompt, zoom, rotation, denoise, seed, seed_mode, feedback_blend, color_coherence, steps, cfg, sampler_name and scheduler. Timeline changes are steps by default. Optional top-level camera easing resolves zoom, pan, and rotation transitions into the frame plan. The renderer independently regulates effective denoise with an optional nonlinear decay envelope. Camera controls include persistent pan_x/pan_y, fractions of source dimensions per generated frame. See README for signs and boundary warnings.

Typical experimental baseline: 4 generation FPS, 24 output FPS, zoom 1.015, denoise 0.30, blend 0.50, coherence 0.80, random seed mode. This is a useful starting point, not a guarantee of stability.

Outputs include starter.png, plan.json, generated PNG frames, reference snapshots and optional preview.mp4. The preview repeats frames; the renderer also supports RIFE interpolation, storyboard archiving and requested/effective denoise logging.

### Unified storyboard and independent postprocessing

Use `storyboard_unified_demo.json` for a roughly 30-second example. A shared clock resolves seconds or one-based bars/beats for both the recursive renderer and output effects. Timeline entries can combine persistent generative settings with transient effects. Legacy configs remain supported. `chain_flux.py --modulate` runs the full pipeline. Without that flag, generation and interpolation run alone. Run `modulate_video.py --config` against an existing unmodulated MP4 to iterate without regeneration. The production example at `samples/storyboard_unified_134bpm.json` preserves the 134 BPM generation and modulation settings.

#### Musical modulation

Opt-in pre-FLUX hue and saturation pulses were validated in a controlled comparison and accepted as a feature (#21). They tint only FLUX's camera-transformed input and are excluded from post-render modulation. Normal feedback blending and palette coherence still run. Post-render effects are the default.

After interpolation, `modulate_video.py` reads the completed video at its playback FPS and applies beat-aligned effects from `samples/music_modulation_bloom.json`. The configuration combines recurring bar rules, one-off bar or time events, exclusion ranges and attack/decay envelopes. NumPy and OpenCV apply the visual effects frame by frame. FFmpeg encodes a separate MP4 with source audio or an optional separate master. The input video and recursive generation are independent of this pass.

The user validated the 134 BPM configuration against a complete five-minute render and reported excellent artistic results and synchronization. The approved bloom crescendo uses highlight persistence across a cut. Real-ESRGAN upscaling remains an optional final pass.

### Redux visual references

Issue #23 adds opt-in visual conditioning from a local image via SigLIP and FLUX.1 Redux. The renderer augments the existing positive conditioning only when a reference is active. Explicit and deterministic random references persist until changed or disabled, and selected images are archived with the run for resume. Standard runs retain the original graph and need no additional models.

## Workstreams

- Recursive FLUX renderer: primary development path. Stable zoom and qualitative thematic transitions demonstrated.
- Video-model research: earlier WAN camera-conditioned clip chaining exposed accumulated degradation. Retain as comparative research, not the primary architecture.
- Postprocessing: upscaling tested qualitatively; neural interpolation (RIFE) and independent beat-aligned modulation validated locally.
- Creative research: study visual techniques and aesthetic references to inform future experiments without assuming how other artists implement them.
- Publishing: document the engineering journey, capture authentic experiment evidence and eventually create a visually rich technical article for a separate personal site.

## Near-term priorities

Use the GitHub issue backlog as the task tracker. README-listed priorities include guided setup (#15), new-starter and palette validation (#14), custom musical crescendos, expanded storyboard documentation and a visual preset gallery with a conceptual stability map. Verify current issue status before implementing.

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

## Reference productions

Preserve Luminous Seed as the original 134 BPM renderer baseline. Miles From Mars is the second approved reference, combining the ceramic starter, temporary Redux conditioning, 0.15 luminance coherence, pre-FLUX color pulses, adaptive denoise, camera easing and post-render modulation. Use `samples/storyboard_miles_from_mars.json` with a separate audio master. Retune the musical grid, recurring intervals and individual events for a new track. The approved render is local.

## Optional luminance coherence

Positive timeline values of `luminance_coherence` select precision_feedback.py for the camera and recursive feedback. The pre-FLUX pulse acts on the rounded upload only. The blend retains the floating-point camera result. Chroma correction precedes partial luma histogram matching against the active color reference. Redux conditioning stays independent. Zero and omitted values use the original renderer and omit the field from resolved frames for legacy plan compatibility. The checkpoint stores the corrected RGB output.

## Optional engineering intake

One caller repository variable, `AUTONOMY_BUDGET`, limits model invocations. The pinned planner reserves from the same ledger for both manual and label-driven proposals. A new expiry refreshes capacity while keeping earlier attempts on the audit branch. This caller does not yet start workers or process free-form replies.

After successful intake, a separately authorized planner can propose milestones using issue text, root names and README excerpts. Only the model job requests the engineering-planner environment. The proposal stops at owner review. It has no Modal integration or authority to execute a render.

The caller in `.github/workflows/engineering.yml` pins the reusable workflow by commit. It uses the caller token for issue reads, task commits and draft updates, with no additional secrets. Owner-applied `autonomous` labels trigger intake on main. The controller checks the live label and event issue number. Manual owner dispatch remains available for recovery.

The separate `.github/workflows/plan-review.yml` caller forwards fresh owner PR comments to the pinned review workflow. The controller validates the live proposal and writes the decision to the task branch. No model secret is passed. Keep the planning ledger and execution permissions separate.

## Local proof boundary for issue 39

The manual workflow pins the generic engineering adapter and loads project policy and renderer files at the dispatch commit on main. It starts from draft 40 revision 19 and checks the current owner approval and budget. Workers inspect the renderer, propose a single fixed-seed storyboard and verify offline preview behavior. The only product file permitted is samples/storyboard_modal_proof.json. The proof substitutes deterministic colors for ComfyUI responses, checks all four input uploads and sampler seeds, and decodes 24 frames. Model quality, transfer, Modal builds, deployment and GPU use require separate validation and authorization.

The inventory check compares the image's renderer sources and seed blob to the reviewed draft before worker execution. Project guidance and the approved milestone travel with the worker request. The preflight fixture and verifier stay outside the model input. The preview check follows the selected integer seed through the dry run and all four sampler requests. The only permitted product addition remains the dedicated proof storyboard.

## Owner decisions on draft 40

The [owner reply](https://github.com/bmantoni/thematic-evolution-ai-video-generator/pull/40#issuecomment-7754200902) and [revision 25 correction](https://github.com/bmantoni/thematic-evolution-ai-video-generator/pull/40#issuecomment-7754387882) establish the following plan for issue 39. The historical answer to the dedicated service user question remains **no**. The owner accepts the current account-wide Modal token temporarily. Selecting visualizer-dev does not restrict what that token can access. The owner reports both Modal credentials configured in GitHub's main-only modal-dev environment and HF_TOKEN stored in the huggingface Secret in visualizer-dev. No credential was tested here.

- **Milestone 4.** Local preparation is authorized. Keep the autonomous draft blocked at the end of milestone 3. Preserve its original decisions and use this amendment for review. Before any privileged step, review the exact main revision, credential scope and spend controls with the owner. Prefer a dedicated restricted credential when available.
- **Milestones 5 and 6.** Prepare the manual preview workflow locally. A separate owner dispatch on the reviewed main SHA authorizes one ten-minute GitHub runner check. The job uses only main code and reads one hash-checked JSON file from draft revision 25. It shares the issue 39 concurrency group, rejects reruns and has no access to modal-dev. Compare the log with the local hashes and decoded properties before advancing.
- **Later stages.** Seek separate approval for a CPU-only build (20 minutes), private model transfer, deployment, GPU execution and publication. Target $5 overall. The monthly workspace limit cannot enforce this per run. Confirm enforceable bounds before spending. Limit execution to one active job, one L40S, five minutes for startup and ten minutes for rendering with no automatic retries. Keep ComfyUI private. Use separate model and output Volumes with unique job directories. Confirm retrieval and review access before publishing a sanitized bundle under 25 MiB for seven days to the draft and tracker.

### Direct model sourcing

The reviewed local file hashes establish the expected content. The private proof will source FLUX.1-dev and ae from black-forest-labs/FLUX.1-dev and both encoders from comfyanonymous/flux_text_encoders. The immutable revisions, sizes, SHA-256 hashes and ComfyUI destination folders are in .engineering/model-sources.json. Use a separate CPU provisioning step with a private model Volume. Keep the token out of GitHub, images, logs and render jobs. The fourth provisioning attempt verified the stored models.

### Headless image for issue 39

The [offline runner proof](https://github.com/bmantoni/thematic-evolution-ai-video-generator/actions/runs/49683204963) matched the local fixture. The next image is defined in deploy/proof and staged with tools/stage_proof_image.py. The existing .engineering/Dockerfile still serves only the simulated worker. The new build checks source integrity, dependency imports, the H.264 encoder and storyboard dry run without starting ComfyUI. A future worker must start the loopback server explicitly. Keep its private model mount separate from job outputs. Remote building, authenticated transfer, deployment and GPU use remain separate approval gates.

### CPU build authorization

The manual build-proof.yml workflow targets the reviewed main SHA in the protected modal-dev GitHub environment. The caller must confirm spending and time controls and authorize a single attempt. The pinned client calls Image.build in an ephemeral visualizer-dev App with no functions. Check the [runbook](../deploy/proof/README.md#manual-build-review) before dispatch. Runner timeouts cannot guarantee provider shutdown or enforce a per-build dollar cap. A completed build would still leave model access, deployment and inference unapproved.

### Model staging for issue 39

The [CPU build](https://github.com/bmantoni/thematic-evolution-ai-video-generator/actions/runs/49689641364) succeeded. The provisioning workflow uses that exact image for one ephemeral CPU sandbox. Only that sandbox receives the huggingface Secret. The reviewed inventory hash pins both upstream revisions, filenames, destinations, sizes and SHA-256 values together. Keep visualizer-proof-models-39 private and separate from outputs. Live transfer, ongoing storage and inference require owner review. See the [transfer runbook](../deploy/proof/README.md#model-transfer-review).

The first attempt created visualizer-proof-models-39 but did not produce a verified receipt. The worker now reports fixed failure categories and permits only empty expected directories or a fully verified inventory. Never infer readiness from Volume existence. Another transfer requires fresh approval.

The second attempt failed at the root mount check before any model access. The next version requires an existing Volume and a fresh 32-byte identity check through its resolved mount root. Unexpected contents and nested links still block transfers. The later successful attempt is recorded below.

### Private render boundary for issue 39

[Provisioning run 49758938366](https://github.com/bmantoni/thematic-evolution-ai-video-generator/actions/runs/49758938366) verified 34,172,222,116 bytes in visualizer-proof-models-39. The receipt digest is 32cdd32121cbf2ad6044dcaa935a108cda2d42eacb1a081f65aada520be608fe. The [milestone 10 configuration](../deploy/proof/README.md#private-render-rehearsal) uses a one-shot sandbox with a read-only model mount, private loopback server and separate output Volume. Each Actions run reserves its own directory. [CPU rehearsal 49765317637](https://github.com/bmantoni/thematic-evolution-ai-video-generator/actions/runs/49765317637) passed. The [GPU proof](../deploy/proof/README.md#private-gpu-proof) requires separate manual approval and reuses the rehearsed feedc8f image. Issues #59 and #60 track deployment and coexistence of engine versions. The draft's autonomous checkpoint remains blocked.

[GPU proof 49771725567](https://github.com/bmantoni/thematic-evolution-ai-video-generator/actions/runs/49771725567) passed CUDA discovery, four recursive steps, authenticated retrieval and independent decoding. Modal reported $0.03 and zero live workers. The [milestone 11.1 benchmark](../deploy/proof/README.md#matched-benchmark) uses the same image and a separate five-second storyboard with fixed seed 12345. No change to release selection or the draft checkpoint.

### Versioned engine deployment (#59)

[Deploy Engine](../deploy/proof/releases.md) publishes a content-addressed manifest and default together to a separate Git branch after private CPU rehearsal. Render bindings survive later default changes. A new owner dispatch is required for every deployment, rollback, GPU render, retry and resume. Historical issue 39 workflows stay on the rehearsed engine. The versioned path supports the fixed proof graph and original inventory. [Run 49805837783](https://github.com/bmantoni/thematic-evolution-ai-video-generator/actions/runs/49805837783) registered the original feedc8f image as the default after CPU rehearsal. Issue #60 covers the newer engine, feature-specific assets and coexistence on Modal.

[Milestone 13.1](../deploy/proof/releases.md#prepare-the-optional-redux-inventory) stages the pinned Redux test inputs in future builds and prepares an owner-approved transfer into a distinct inventory-specific Volume. Existing releases remain compatible. No live transfer, additional mount or updated release is implied by this preparation.

[Transfer 49928496838](https://github.com/bmantoni/thematic-evolution-ai-video-generator/actions/runs/49928496838) verified both Redux weights in visualizer-redux-c45861b95a200afa. Milestone 13.2 adds the [candidate deployment path](../deploy/proof/releases.md), two read-only inventories and CPU discovery of the extended graph. The baseline retains its original digest and single inventory. Live candidate registration, default promotion and GPU testing are distinct operations.

Milestone 13.3 adds an explicit two-frame pause for [release continuity testing](../deploy/proof/releases.md#test-coexistence-and-rollback). [Run 50007639211](https://github.com/bmantoni/thematic-evolution-ai-video-generator/actions/runs/50007639211) registered V2 (73d0df78) while retaining V1 (52786646) as default. Check engine-releases/registry.json for the current default.

[V2 promotion](https://github.com/bmantoni/thematic-evolution-ai-video-generator/actions/runs/50011018229) succeeded. Milestone 13.4 adds an explicit [Redux proof](../deploy/proof/releases.md#test-redux-and-luminance-coherence) using the V2 ceramic storyboard, a verified reference sequence and a CPU control for luminance correction. Existing default renders keep their original board.
