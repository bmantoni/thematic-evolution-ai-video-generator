# Project context

Snapshot: 2026-12-19. Intended for engineering and publishing agents. Consult the README and current source for authoritative implementation details and the [development journal](development-journal.md) for research history.

## Render defaults and confirmation (#112)

`visualizer setup` saves client defaults outside the checkout. The storyboard sets playback length. `--modal-max-render-time` (legacy alias `--seconds`) limits one remote worker. Pass it to setup for a default or to render for a single job. The interactive launcher checks the captured inputs, resolves one engine and asks before generation. Preview with `--check`. Unattended generation still requires `--render` and an explicit Modal runtime limit for paid runs. Existing manifests remain authoritative. Newly prepared manifests live only in the validated snapshot.

## Progress and compute estimates (#112)

The client reads existing frame-start messages from local ComfyUI generation and the pinned Modal runner. Only a successful process exit completes the count. The [estimate](modal.md#understand-the-estimate) uses the same resource profile as the sandbox launch. It never changes authorization or retries. Retrieval does not request new compute.

## Job history and reconnection (#112)

`jobs` lists local receipts and per-user shortcuts without login. The ID in `request.json` identifies the remote result. The saved sandbox ID lets `status` and `watch` poll an existing worker. `download` and legacy retrieval share verification and finishing. The four monitoring and download commands never select an engine or launch compute. See [job recovery](modal.md#find-an-existing-render).

## Interrupted renders (#112)

`visualizer resume` uses the original output and checkpoint records. Local jobs retain a validated input copy under `inputs/` and engine state under `generation/`. Cloud jobs mirror the fixed checkpoint files, PNGs and frame records into the private results Volume. The client verifies the prefix before requesting approval. A continuation rechecks the binding in fresh local worker storage and calls the pinned engine with `--resume`. A changed default release alone does not invalidate the pin. The CLI uses one new job per approved continuation. See [recovery behavior](modal.md#continue-an-interrupted-render).

## Linux and WSL (#113)

The [Linux guide](linux.md) covers the shared Python CLI, native bundle validation, Windows interoperability and future container requirements. Ubuntu 24.04 and the Linux verification image use the CPU client. Modal retains the locked generation image. Windows can keep using Docker for checking and the existing local renderer. Running the CLI in WSL uses native validation even for Windows-mounted files.

## Issue #69 · Portable sizing and private input preparation

The local recursive renderer supports optional [storyboard resolution](storyboards.md). Omission retains the original centered fit. Explicit dimensions require aligned pixels and the original aspect ratio. Checkpoint recovery checks effective sizing. `render_inputs.validate_bundle` provides offline validation and a pinned in-memory snapshot under trusted `RenderLimits`. The initial effective pixel ceiling is 1,327,104.

The accepted offline fixtures exercise 1024 × 576 and 1536 × 864 with 120 generated frames and 720 decoded frames at 24 FPS. Inference and interpolation are simulated. See [the developer reference](rendering-internals.md) for file formats, limits and estimates.

[The owner CLI](modal.md#render-your-video) resolves the promoted release or a full release ID once per job. V1 and V2 lack private bundle support. Version names in `engine-versions.json` map application releases to tested immutable engine IDs. Extracted ZIP clients read GitHub metadata over HTTPS. Explicit `--dev` mode snapshots checkout code on the V2 runtime. Release mode sends only the job runner and uses the selected image's renderer. Both modes save the request before upload and finish locally with RIFE and FFmpeg.

For #110, the same checked bundle now drives local ComfyUI with `--local` or the Modal modes. The engine consumes the generation settings and pre-Flux effects. The client retains a digest-checked storyboard for post effects and verifies both exports. The local CLI uses the bundle limits. Direct `chain_flux.py` use remains available for longer local projects.

The owner approved the native 30-second development render using the saved luminance plan. [The journal](development-journal.md) records the failed fixed-seed run and the successful randomized comparison. The Windows checker and synthetic transfer tests use simulated storage. The CLI uses real Volumes. Cross-run GPU resume and cleanup remain separate from retrieval.

### Private dispatch with a released engine

Step 12 connects `tools.engine_release.main` to `PrivateDispatch` through an injected `private_context`. The offline path shares owner, reviewed-main and first-attempt authorization with packaged renders. Private requests require their own approval and an explicit `RenderBudget`. `engine_registry.private_target` parses an opaque reference and a fresh release selector or resume source.

The bind operation resolves the trusted snapshot mapping and performs private preflight before compute. Render consumes the matching pending binding and preserves the selected release even if the default changes. Resume requires independent checkpoint evidence and the original allowance ledger. `tools.private_render.run_private` validates the inputs and continuation, accounts for cumulative usage and requires verified video completion for dispatch success. Failure does not trigger an automatic retry.

The accepted synthetic tests exercise this connection in one process. The pending bindings, simulated storage, private registry and trusted reference mappings do not persist across independent hosted jobs. Without an injected context, private dispatch fails closed. The existing Render with released engine workflow retains its packaged options. See the [hosted handoff](rendering-internals.md#starting-and-resuming-a-custom-render-in-tests) for protected workflow, durable storage, worker and live validation work.

### Private render worker handoff

Step 10 uses `tools.private_render.run_private` on Linux CPU with simulated storage. `private_inputs.staged_snapshot` retrieves the selected stored snapshot. `engine_registry.bind_private` independently validates the staged bundle and resolves the release. The stored inventory must match the validated manifest and payload hashes. The temporary input directory is removed before `worker(inputs, config)` runs. Preflight failures expose only `Private render preflight failed` to the caller.

- `RenderInputs` carries storyboard and starter bytes, reference payloads, validated plan, hashes and output destination. Workers should consume these bytes directly without fetching the bundle again.
- `config` supplies the selected release, job pin and resume source. The pin binds the original root, private inputs and limits, engine and model inventories. The caller receives the updated registry and worker result. Keep private payloads out of logs and registry records.
- For `resume:<source-run>`, the caller supplies an independently trusted original root and source output inventory digest. The registry preserves the original binding across default changes. The CPU stage checks the version 2 checkpoint against that binding, starter identity and effective dimensions. It verifies the fitted starter pixels and a contiguous, nonempty frame prefix within the validated plan, including frame metadata and checksums.
- On resume, `config['checkpoint']` carries `files`, `completed_frames` and `inventory_sha256`. The worker should restore those verified files and continue at the first unfinished frame. Checkpoint bytes remain outside the registry. The [bounded rehearsal](rendering-internals.md#bounded-private-render-rehearsal) tracks usage by original job in simulated output storage. The private registry records usage and performance. A finished result requires an independently verified video.

The packaged release path continues to use `engine_registry.bind` and its existing checkpoint copy and restore flow. It requires no private snapshot or private continuation metadata.

## Release and Modal verification

[Issue #69](https://github.com/bmantoni/thematic-evolution-ai-video-generator/issues/69) milestone 7 covers verification policy only. [PR #72](https://github.com/bmantoni/thematic-evolution-ai-video-generator/pull/72) merged the offline work after milestone 6. The approval for that draft ended with the first five edit milestones. The operation has its own receipt. Future AE execution requires a new reviewed plan on a fresh draft.

The [policy](../.engineering/verification.json) names 14 additional files. The paths apply across tasks once merged. No directory is generally writable.

| Work | Added editable paths | Offline evidence |
| --- | --- | --- |
| Release packaging and binding | `tools/stage_proof_image.py`, `deploy/proof/Dockerfile`, `tools/engine_registry.py`, `tools/engine_release.py`, `tests/test_proof_image.py`, `tests/test_engine_releases.py` | Staged files, imports, pinned assets, release selection, older releases, checkpoint continuation and dispatch guards |
| Private storage and worker | `tools/private_inputs.py`, `tools/private_render.py`, `deploy/proof/render_job.py`, `tests/test_private_inputs.py`, `tests/test_private_render.py` | Synthetic capture and Docker boundary tests, immutable publication, retrieval, retention, conditional cleanup and sanitized failures. Worker tests cover mocked Modal calls, owner approvals, timeouts and failure without retry. |
| Video checks and documentation | `tools/verify_proof_video.py`, `deploy/proof/README.md`, `deploy/proof/releases.md` | FFmpeg decode and rejection cases, plus the existing offline render tests. Review documentation manually. |

The four checks cover compilation and JSON, baseline timing, fixed regressions and the extended media suite. The extended runner uses pinned wheels, performs no inference and rejects skipped tests. It requires selected integration test names to remain present. Inspect the assertions during review because the test files are editable. If Git is unavailable, only the real registry race is reserved for the Git-equipped pre-merge suite. Run that test before accepting registry changes.

The controller can read workflow paths for planning but rejects them as edit targets. Keep `.github/workflows/render-engine.yml` in an owner-managed PR for milestone 12. Inspect owner identity, main revision, first attempt, bounds, environment and separation of registry writes from provider credentials. Keep workflow callers, verification policy, model inventories, dependency locks, release records and credentials outside worker authority. A draft cannot activate its own policy. All live operations still require separate owner authorization.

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

The [standard caller pair](../.engineering/ae.json) comes from AE 8336ccd. The planning agent can revise the proposal from existing answers. Later decisions stay with their milestones. The owner reviews the revised proposal before any implementation. The 10,000-character reply limit covers ordinary review and owner-dispatched recovery, including a rejection before reservation. Review checks credential availability before reserving interpretation. The owner can retry an unchanged reply once through the interpreter on an unapproved draft using one shared slot. The planner sees a filtered checkout, project guidance, issue criteria and declared operations. Only the personal repository owner can enroll their own issue and direct work with new comments. Approval of an eligible prefix may start verified draft commits. The repository variable `AUTONOMY_BUDGET` covers planning, steering, replanning and worker invocations. Live operations, releases and merges remain separate decisions.

[Verification policy](../.engineering/verification.json) applies across tasks without numbering milestones. Only the listed paths are editable. The controller uses standard-library checks from [checks.py](../.engineering/checks.py) with read-only files, no network and no model credentials. Keep the protected tests, workflow configuration, project operation adapters and release controls outside worker edits. If a plan needs additional paths, review them before execution. The lightweight checks complement the full local test suite and the independent baseline rehearsal.

The [operation catalog](../.engineering/operations.json) registers only a local simulated preview. The project workflow adapts AE's local example by removing the service job and installing Pillow and FFmpeg on both Ubuntu runners. The operation accepts no user files. The execution job checks pinned inputs and simulated recursive generation. The second job checks the report against its own checkout, repeats the fixture and verifies the digest. Only public fixture metadata is expected in the artifact. Check the [operation procedure](../README.md#project-operation-for-the-offline-preview) for authorization.

## Modal operations

The other three workflows retain their own triggers for provisioning, deployment and rendering. None is callable through AE. The existing fixed-input render and release workflows require explicit owner confirmation, separate credentials and project-specific limits. Adding live AE operations requires a reviewed private input and evidence path, cost ceiling and idempotent adapter. Preserve the original task history. The standard upgrade does not migrate the earlier task on #40.

[Provision model weights](../deploy/proof/README.md#model-transfer-review) handles both inventories with separate mounts and receipts. Keep the account-wide Modal credential in the protected main-only modal-dev environment and HF_TOKEN in the huggingface secret in visualizer-dev. One run verifies or downloads all six weights directly from Hugging Face. No weights pass through GitHub or the laptop.

[Issue #39](https://github.com/bmantoni/thematic-evolution-ai-video-generator/issues/39) and [draft #40](https://github.com/bmantoni/thematic-evolution-ai-video-generator/pull/40) retain the original trial history. See the [review record](../deploy/proof/issue-39-review.md) for technical results and outstanding acceptance. The baseline storyboard now ships with the source. Deployments read it from the same commit as the renderer.

### Versioned engine deployment (#59)

[Deploy Engine](../deploy/proof/releases.md) publishes a content-addressed manifest and default together to a separate Git branch after private CPU rehearsal. Render bindings survive later default changes. A new owner dispatch is required for every deployment, rollback, GPU render, retry and resume. The versioned path supports the fixed proof graph and original inventory. [Run 49805837783](https://github.com/bmantoni/thematic-evolution-ai-video-generator/actions/runs/49805837783) registered the original feedc8f image as the default after CPU rehearsal. Issue #60 covers the newer engine, feature-specific assets and coexistence on Modal.

[Milestone 13.1](../deploy/proof/releases.md#redux-inventory) stages the pinned Redux test inputs in future builds and prepares an owner-approved transfer into a distinct inventory-specific Volume. Existing releases remain compatible. No live transfer, additional mount or updated release is implied by this preparation.

[Transfer 49928496838](https://github.com/bmantoni/thematic-evolution-ai-video-generator/actions/runs/49928496838) verified both Redux weights in visualizer-redux-c45861b95a200afa. Milestone 13.2 adds the [candidate deployment path](../deploy/proof/releases.md), two read-only inventories and CPU discovery of the extended graph. The baseline retains its original digest and single inventory. Live candidate registration, default promotion and GPU testing are distinct operations.

[V2 promotion](https://github.com/bmantoni/thematic-evolution-ai-video-generator/actions/runs/50011018229) retained V1 for existing jobs. [The Redux run](https://github.com/bmantoni/thematic-evolution-ai-video-generator/actions/runs/50014256631) passed and the owner approved the visual result. Check engine-releases/registry.json for the live default. The current workflow supports packaged boards. [Issue #69](https://github.com/bmantoni/thematic-evolution-ai-video-generator/issues/69) tracks new inputs and higher resolutions.

### Issue 69 verification upgrade

The standard callers come from AE 4cd77f9. The main-branch verification policy explicitly accepts receipts from 5e3a0bc for the in-flight draft. It runs every present editable unittest module with pinned Pillow, NumPy and headless OpenCV, including newly added tests. Two pre-existing FFmpeg tests may skip in the offline image. Test discovery uses the current trusted policy even when the draft predates the upgrade. Keep the video operation separate.

### Offline video verification

The local adoption suite checks the offline image imports using only the files declared by its Dockerfile. Keep the copy list, ignore exceptions, policy inputs and static inventory aligned. Windows runs the portable checks and a synthetic skip rejection test. Linux runs the full editable suite with zero skips.

AE 66027ae replaces the previous skip exceptions. The current policy requires FFmpeg and FFprobe, uses a hash-pinned binary wheel in Linux verification and requires zero skipped tests. The editable suite includes all offline test modules and runs once in the extended profile. The separate baseline check runs five fixed regressions. The current main policy accepts both prior main revisions for signed draft history. The test container has no network, credentials or GPU. Local adoption tests require both video tools on PATH or the matching binary wheel.

### Operation decisions on draft PRs

AE 6fa11e8 asks about the next registered operation after the approved edit milestones pass. The project catalog supplies the limits and checks. A PR reply can confirm the scope. The reviewed checkpoint still needs a separate merge and the exact operation needs owner approval through Project operation. The verification policy retains the prior main revision for existing signed handoffs.

### Candidate integration checks

The build context and Docker copy list must include every local top-level renderer import. The resolution module is identical to the one on draft #72, so either branch can build independently. Keep project operation controller checkouts aligned with the installed AE revision when upgrading.

The release registry retains the pre-resolution Redux file set. Adding a staged dependency to new builds must leave existing content-addressed releases and their defaults readable.
