# Project context

For engineering and publishing agents. Consult the README and current source for authoritative implementation details and the [development journal](development-journal.md) for research history.

For agent-assisted creative work, start with the [hybrid creative guide](authoring/creative-principles.md). The [authoring roadmap](https://github.com/bmantoni/thematic-evolution-ai-video-generator/issues/148) separates optional agent guidance from engine execution.

## Hybrid engine and v2.0 (#157)

The [component map](hybrid-readiness.md#ownership-and-dependencies) describes the hybrid package and its shared dependencies. Use the [hybrid inventory and license review](hybrid-models.md#sources-and-terms) for model decisions. Keep v1 commands behind `tools/legacy_cli.py`. A hybrid production should remain usable without the v1 deployment tree. Preserve existing project records, shot identities and entry points across refactors.

For v2.0.0, start with [migration](migration-v2.md) and [packaging](release-example.md#package-a-hybrid-release). The CLI resolves the application version through `tools/hybrid/versions.json` without changing the original Modal deployment or the v1 registry.

The [hybrid deployment guide](hybrid-deployment.md) covers the three owner-dispatched workflows. Hybrid releases live in Modal separately from the v1 registry. The [26.5 trial](hybrid-readiness.md#265-candidate-validation) verified a private hybrid candidate and read-only retrieval. Promotion and publication require separate decisions.

New productions use [cue-aware transition timing](hybrid-cli.md#transition-timing). The primary workflow uses local Z-Image Base, CPU CLIP and browser review before bounded LTX animation on Modal. Finish locally. Local LTX is optional. [Cloud discovery](hybrid-engine.md#proposed-modal-discovery) can follow v2.0. Use the [featured production checklist](release-example.md) when packaging the release.

The [full reference](reference-production.md#compare-a-complete-film) replayed privately from 30 cached shots, including the final wrap. Keep the historical edit and media outside Git. The [multi-scene coordinator](hybrid-cli.md#produce-a-complete-storyboard) walks a single board, uses verified endpoints and keeps older proposals and cuts available. The 30-shot rehearsal used simulated models with real assembly. The [whole-film pass](hybrid-cli.md#finish-a-whole-film-automatically) combines compatible edits before encoding. The artist approved a 76-second transfer trial with five local and 14 Modal shots. See the [integration assessment](hybrid-readiness.md) for the assessment completed in [#146](https://github.com/bmantoni/thematic-evolution-ai-video-generator/issues/146). [#157](https://github.com/bmantoni/thematic-evolution-ai-video-generator/issues/157) tracks the release. The public v1.4.0 deployment remains unchanged.

See the [two-minute production and design](hybrid-engine.md) for target behavior. The [hybrid CLI](hybrid-cli.md) compiles high-level cues and can replay the verified cached opening. For the next transition it can generate recursive Z-Image stills on local ComfyUI, suggest keyframes with CPU CLIP and save artist selections from the browser or CLI. The [director](hybrid-cli.md#direct-a-transition) plans guide timing and conditioning, offers intermediate stops and accepts verified shot handoffs. The [transformation continuity pass](hybrid-cli.md#smooth-transformations) detects repeated uneven changes, interpolates locally between retained frames, and redistributes timing inside guide intervals while preserving the saved glide. The optional [finish command](hybrid-cli.md#finish-camera-motion-locally) detects speed changes and can use local RIFE while protecting intervals and musical cues. The [production CLI](hybrid-cli.md#render-and-resume-a-chapter) previews reuse and cost, limits new local or Modal LTX jobs, reconnects, and assembles verified shots offline. The city trial recovered a completed Modal shot after client authentication expired. [Transition choreography](hybrid-cli.md#direct-a-transition) uses selected stills, fixed arrival times and an optional animation note. The engine sets timing and guide influence locally. Keep captioning and creative interpretation in authoring. See #147 for the moving comparison. Prefer the single-frame handoff for structural growth and ease camera speed separately. The [forward glide](hybrid-cli.md#carry-a-forward-glide-into-the-next-scene) can extend a forward approach across a chapter with a bounded crop. It preserves the opening and timing, then exports a matching handoff for discovery and production. Use the [study](hybrid-cli.md#preview-a-forward-glide) for standalone excerpts. The released renderer remains unchanged.

## Automatic scene measurements (#136)

New scene searches in the development engine use a grayscale copy capped at 1024 pixels on the long edge. The detector measures both the pre-transition image and the candidates at that scale. CLIP and the feedback loop still receive their original inputs. Direct checkpoints record the first cue eligible for normalized analysis. An absent marker on resume preserves native measurement. Local CLI resumes still require the original engine. A branch inherits the parent boundary when available, otherwise new searches use the new detector starting at the cut. Modal v1.4.0 still uses native measurements. Carry the boundary in hosted reports before deploying a normalized engine so future branches can replay its choices.

[Compare detector choices offline](frame-analysis.md#compare-scene-detection-at-two-scales) · [Evidence and limitations](development-journal.md#milestone-221--measure-scenes-at-a-common-scale-136)

## Contrast and color diagnostics (#136)

The optional [feedback probe](frame-analysis.md#diagnose-contrast-and-color-drift) measures strong local edges, endpoint counts for individual colors and brightness across the feedback stages. Check matched recursive sequences before changing processing defaults. A single prediction can gain contrast even as subsequent images lose recognizable texture.

## Branching from a source frame (#130)

[Choose a branch point](frame-analysis.md#choose-a-branch-point) with `visualizer branch`. A cut includes the selected zero-based source frame. The picker uses the frame analysis viewer and emits a Bash or PowerShell command for checking that specific cut. Local jobs use their saved inputs and generation checkpoint. Downloaded Modal jobs use the original input bundle and saved report. All previews are offline.

[Local takes](frame-analysis.md#render-the-new-ending-locally) require `--local --render`. A separate request records the parent, engine, cut, kept PNG hashes, optional base seed and every effective seed. Keep the original bundle intact. Applying the seed sequence to the resolved plan preserves the timing of holds, transitions, references and effects. The renderer checks the resulting plan digest before initializing the new checkpoint. Imported PNGs enter the normal recovery path for color references, feedback, camera motion and scene selection. Local resume uses the child's saved inputs and checks its preserved frames before tail recovery. Branch creation on Modal remains a later increment.

**Future cue edits (21.3).** The [branch command](frame-analysis.md#revise-the-next-scene) can replace directions on the next named scene or accept an edited storyboard copy. Only future generation settings on existing cues can change. Validate the new bundle and compare the resolved settings through the cut. Replay the earlier scene's release against its saved anchor when denoise or blend changes. Reuse the parent's effective seeds unless the artist asks for a new sequence. The child saves its own revised board, manifest and effects.

## Scene engine packaging (#127)

The [v1.4.0 image](../deploy/proof/releases.md#engine-file-inventories) includes four runtime modules from `tools/`. The updated registry reads both the original private renderer and the expanded inventory. The CLI accepts [cloud scene jobs](modal.md#automatic-scenes-on-modal) only on releases advertising `clip-b32-v1`. The worker checks model hashes before starting ComfyUI. The [candidate](https://github.com/bmantoni/thematic-evolution-ai-video-generator/issues/127) passed CPU rehearsal. The GPU trial reproduced the wolf and spiral. The canyon stayed inside a small opening. The artist approved release after a local seed variation from frame 39. The version map pins v1.4.0 to the tested image and retains v1.3.0. Branching is tracked in [#130](https://github.com/bmantoni/thematic-evolution-ai-video-generator/issues/130).

## Storyboard authoring

Follow the [authoring guide](storyboard-authoring.md) to turn an artist's scene ideas and musical landmarks into one checked storyboard. A scene can establish an image, transform through a shared feature, settle, elaborate on a specific detail, and transform again. Keep these phases in the creative plan. The artist sets the scene cues. The local engine can select an anchor and guide the transition, settling and release. A future guided skill can use this same process and [worked example](examples/wolf-valley-forest.json).

## Offline frame diagnostics (#125)

[Frame analysis](frame-analysis.md) compares saved source frames and reconstructed storyboard cues locally. 19.1 and 19.2 are developer diagnostics. The renderer and offline replay share the selection metrics in `tools/scene_selection.py`. Only offline reports compute edge density, entropy and local contrast. The first tool only sees the combined feedback result. Its phase boundaries, preferred frames and observations are per-run metadata. The second tool, [local feedback capture](frame-analysis.md#capture-the-feedback-stages), observes individual generation stages on selected source indices. 19.3 adds [offline blend replay](frame-analysis.md#replay-blending-offline) for floating-point captures. Every comparison starts from the recorded input pair. These diagnostics leave production behavior unchanged. The existing Modal release does not capture intermediate stages.

The 19.5.1 [offline selector](frame-analysis.md#find-a-frame-to-hold) searches artist-defined time windows in source order. It records the first qualifying frame or abstains. It compares decisions with annotations afterward. 19.5.2 lets a local `chain_flux.py` run [apply that rule](storyboards.md#let-the-renderer-choose-when-to-hold) inside an optional `adaptive_hold` window. The resolved plan binds the algorithm and timing to the checkpoint. Replaying verified PNGs reconstructs the selector state. Camera-only ticks reuse the explicit hold path. Manual `adaptive_hold` windows remain specific to direct local runs. The 19.5.3 [offline easing comparison](frame-analysis.md#compare-smoother-holds) uses completed local interpolations to test the timing of shape changes independently of camera movement. It leaves engine defaults and storyboard fields unchanged.

Following artist review, 19.5.3 and 19.5.4 share a [generative stabilization experiment](storyboards.md#let-the-scene-keep-changing). In local `chain_flux.py`, supplying `adaptive_hold.elaboration_prompt` keeps generation active throughout the selected interval. The controller uses the camera-aligned anchor to reinforce the live feedback input, lowers denoise and blend while settling, then eases toward the next cue. An omitted prompt preserves the camera-only path. Generate the wording by hand for now. Dynamic prompt creation remains future work.

**19.5.5** makes the artist-approved evolving cavern the default for new [local scenes](storyboards.md#describe-a-scene-and-let-it-evolve). Both `chain_flux.py` and `visualizer render --local` accept timed `scene` entries and optional cue-level `elaboration_prompt`. A missing action reuses the scene prompt and continues generation. `storyboard_timing.py` resolves the clock and sampling defaults. `tools/scene_lifecycle.py` bounds searches by transition cues and explicit holds. `tools/adaptive_holds.py` applies the same selector and moving anchor as the trial. Existing plain prompt boards retain their behavior unless opted in. Local job identity covers the additional selector modules. Both reference plans and decisions matched in offline replay. The artist rejected the first simple-board trial. The wolf persisted instead of becoming a spiral, and the cavern lost its palette and fine structure.

**19.5.5a** restores [palette and brightness defaults](storyboards.md#palette-and-brightness) on new `scene` entries. Use the opening and spiral-arrival settings from the approved reference. Each authored channel persists independently. Direct scene checkpoints from this step record `scene_defaults: coherence-v1`. Older checkpoints replay their original defaults and must still match the entire plan. The local CLI continues to require its original engine for resume. Preserve the failed control and the approved takes.

**19.5.5b** adds [automatic transitions](storyboards.md#guide-a-transformation) to later scenes. `tools/scene_lifecycle.py` expands timing into sampling, camera and optional Redux cues. The optional `transition_prompt` hands off to the destination at the peak. Selection observes the change from the start and cannot anchor on the transition wording. Direct checkpoints from that step record `choreography-v1`. Older runs retain their original curves. Plain prompt timelines, manual holds and released engines stay unchanged.

**19.5.5c** adds [destination checks](storyboards.md#check-whether-the-destination-arrived) for later local scenes. Fresh direct checkpoints use `readiness-v1` and pin `scene_readiness` to timing or local CLIP. The versioned model lives in the selected Python environment. Installation alone fetches weights. Rendering verifies the hashes before use. Recovery replays the verified source PNGs with the saved method, including a pending first match. Old checkpoints keep their original selection behavior. The matcher vetoes early decisions and leaves the existing score and timing budget in control. The artist approved the revised wolf, spiral and canyon take. For the controlled prompt comparison, see the [19.6 authoring lesson](storyboard-authoring.md#compose-the-destination).

## Render defaults and confirmation (#112)

`visualizer setup` saves client defaults outside the checkout. The storyboard sets playback length. `--modal-max-render-time` (legacy alias `--seconds`) limits one remote worker. Pass it to setup for a default or to render for a single job. The interactive launcher checks the captured inputs, resolves one engine and asks before generation. Preview with `--check`. Unattended generation still requires `--render` and an explicit Modal runtime limit for paid runs. Existing manifests remain authoritative. Newly prepared manifests live only in the validated snapshot.

## Progress and compute estimates (#112)

The client reads existing frame-start messages from local ComfyUI generation and the pinned Modal runner. Only a successful process exit completes the count. The [estimate](modal.md#understand-the-estimate) uses the same resource profile as the sandbox launch. It never changes authorization or retries. Retrieval does not request new compute.

## Job history and reconnection (#112)

`jobs` lists local receipts and per-user shortcuts without login. The ID in `request.json` identifies the remote result. The saved sandbox ID lets `status` and `watch` poll an existing worker. `download` and legacy retrieval share verification and finishing. The four monitoring and download commands never select an engine or launch compute. See [job recovery](modal.md#find-an-existing-render).

## Interrupted renders (#112)

`visualizer resume` uses the original output and checkpoint records. Local jobs retain a validated input copy under `inputs/` and engine state under `generation/`. Cloud jobs mirror the fixed checkpoint files, PNGs and frame records into the private results Volume. The client verifies the prefix before requesting approval. A continuation rechecks the binding in fresh local worker storage and calls the pinned engine with `--resume`. A changed default release alone does not invalidate the pin. The CLI uses one new job per approved continuation. See [recovery behavior](modal.md#continue-an-interrupted-render).

## Render storage (#112)

`visualizer storage` groups the Modal input and output volumes by job ID, independently of local history. `cleanup` previews one job, requires typed confirmation, rechecks metadata and worker activity, and verifies removal. The two volume operations are separate. A partial deletion remains visible for a fresh preview. Older workflow previews and rehearsals have output folders only.

## Native Full HD trial (#112)

The v1.4.0 renderer mirrors four rows at each vertical edge to give FLUX a 1920 × 1088 canvas. It removes those rows before feedback and checkpointing. The starter, feedback history and video retain their original 1920 × 1080 pixels. Omitted resolution still uses legacy fitting. The CLI checks v1.3.0 limits before launching that engine. The trial permits a maximum of 8,400 seconds per worker. Existing user defaults are unchanged.

## Linux and WSL (#113)

The [Linux guide](linux.md) covers the shared Python CLI, native bundle validation, Windows interoperability and future container requirements. Ubuntu 24.04 and the Linux verification image use the CPU client. Modal retains the locked generation image. Windows can keep using Docker for checking and the existing local renderer. Running the CLI in WSL uses native validation even for Windows-mounted files.

## Issue #69 · Portable sizing and private input preparation

The local recursive renderer supports optional [storyboard resolution](storyboards.md). Omission retains the original centered fit. Explicit dimensions require aligned pixels and the original aspect ratio. Checkpoint recovery checks effective sizing. `render_inputs.validate_bundle` provides offline validation and a pinned in-memory snapshot under trusted `RenderLimits`. The [starter size guide](storyboards.md#choose-a-size) lists aligned 16:9 resolutions. The effective pixel ceiling is 1,327,104 on v1.3.0 and 2,073,600 on v1.4.0.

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

## Objective

Create a local, storyboard-driven generative renderer for continuous psychedelic visual evolution, with controllable geometry, transformation velocity, palette and thematic progression. A unified version-2 storyboard can author world-building and musical expression together. Rendering and modulation remain independent passes.

## Current architecture

The released FLUX renderer uses `chain_flux.py`, with adaptive denoise, pan and integrated RIFE interpolation. Python orchestrates a local ComfyUI FLUX.1-dev img2img API workflow (flux-fp16-image-to-image.json, FP8 runtime diffusion weights). Pillow, NumPy and OpenCV handle camera movement, guarded texture blending and color correction. FFmpeg creates optional MP4 previews.

Per generated frame:
1. Apply affine zoom/rotation/pan to the previous processed frame.
2. Run FLUX img2img with active storyboard settings.
3. Use the feedback weight for the base mix, then select coherent brightness detail from the two inputs. Both camera paths use guarded choice on new partial blends.
4. Apply optional YCbCr chroma histogram matching toward the active reference.
5. Save the corrected frame and feed it back into the next iteration.

A [hold](storyboards.md#hold-a-scene-while-the-camera-moves) takes its anchor from the starter or the generated frame at a cue. Each held view uses a cumulative inverse camera transform from that anchor. The normal timeline continues, with no ComfyUI requests for camera-only frames. Resume rebuilds the transform from the signed plan. Pre-19.3 checkpoints continue with the historical weighted blend.

The README documents persistent timeline settings and one-shot color_reference events (current/original). Supported controls include prompt, zoom, rotation, denoise, seed, seed_mode, feedback_blend, color_coherence, steps, cfg, sampler_name and scheduler. Timeline changes are steps by default. Optional top-level camera easing resolves zoom, pan, and rotation transitions into the frame plan. The renderer independently regulates effective denoise with an optional nonlinear decay envelope. Camera controls include persistent pan_x/pan_y, fractions of source dimensions per generated frame. See README for signs and boundary warnings.

Typical experimental baseline: 4 generation FPS, 24 output FPS, zoom 1.015, denoise 0.30, blend 0.50, coherence 0.80, random seed mode. This is a useful starting point, not a guarantee of stability.

Outputs include starter.png, plan.json, generated PNG frames, reference snapshots and optional preview.mp4. The preview repeats frames; the renderer also supports RIFE interpolation, storyboard archiving and requested/effective denoise logging.

### Unified storyboard and independent postprocessing

Use `docs/examples/storyboard_unified_demo.json` for a roughly 30-second example. A shared clock resolves seconds or one-based bars/beats for both the recursive renderer and output effects. Timeline entries can combine persistent generative settings with transient effects. Legacy configs remain supported. `chain_flux.py --modulate` runs the full pipeline. Without that flag, generation and interpolation run alone. Run `modulate_video.py --config` against an existing unmodulated MP4 to iterate without regeneration. The production example at `samples/storyboard_unified_134bpm.json` preserves the 134 BPM generation and modulation settings.

#### Musical modulation

Opt-in pre-FLUX hue and saturation pulses were validated in a controlled comparison and accepted as a feature (#21). They tint only FLUX's camera-transformed input and are excluded from post-render modulation. Normal feedback blending and palette coherence still run. Post-render effects are the default.

After interpolation, `modulate_video.py` reads the completed video at its playback FPS and applies beat-aligned effects from `docs/examples/music_modulation_bloom.json`. The configuration combines recurring bar rules, one-off bar or time events, exclusion ranges and attack/decay envelopes. NumPy and OpenCV apply the visual effects frame by frame. FFmpeg encodes a separate MP4 with source audio or an optional separate master. The input video and recursive generation are independent of this pass.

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

Keep one [canonical storyboard per release](../samples/README.md) in `samples/` and starter images in `samples/starters/`. Put focused teaching examples in `docs/examples/`. The deployment fixtures live in `deploy/proof/fixtures/`. Map their source paths to the original worker layout when packaging an engine. The scene example and manual example are independent authoring choices.

Preserve Luminous Seed as the original 134 BPM renderer baseline. Miles From Mars is the second approved reference, combining the ceramic starter, temporary Redux conditioning, 0.15 luminance coherence, pre-FLUX color pulses, adaptive denoise, camera easing and post-render modulation. Use `samples/storyboard_miles_from_mars.json` with a separate audio master. Retune the musical grid, recurring intervals and individual events for a new track. The approved render is local.

## Optional luminance coherence

Positive timeline values of `luminance_coherence` select precision_feedback.py for the camera and recursive feedback. The pre-FLUX pulse acts on the rounded upload only. The blend retains the floating-point camera result. Chroma correction precedes partial luma histogram matching against the active color reference. Redux conditioning stays independent. Zero and omitted values use the 8-bit camera and palette path and omit the field from resolved frames for legacy plan compatibility. The checkpoint stores the corrected RGB output.

## Modal operations

The three owner-dispatched workflows are **Provision model weights**, **Deploy Engine** and **Render with released engine**. The last one runs a packaged GPU preview of a selected release. The CLI runs custom storyboards independently. See [the maintainer guide](modal.md#for-maintainers).

[Provision model weights](../deploy/proof/README.md#model-transfer-review) handles both inventories with separate mounts and receipts. Keep the account-wide Modal credential in the protected main-only modal-dev environment and HF_TOKEN in the huggingface secret in visualizer-dev. One run verifies or downloads all six weights directly from Hugging Face. No weights pass through GitHub or the laptop.

[Issue #39](https://github.com/bmantoni/thematic-evolution-ai-video-generator/issues/39) and [draft #40](https://github.com/bmantoni/thematic-evolution-ai-video-generator/pull/40) retain the original trial history. See the [review record](../deploy/proof/issue-39-review.md) for technical results and outstanding acceptance. The baseline storyboard now ships with the source. Deployments read it from the same commit as the renderer.

### Versioned engine deployment (#59)

[Deploy Engine](../deploy/proof/releases.md) publishes a content-addressed manifest and default together to a separate Git branch after private CPU rehearsal. Render bindings survive later default changes. A new owner dispatch is required for every deployment, rollback, GPU render, retry and resume. The versioned path supports the fixed proof graph and original inventory. [Run 49805837783](https://github.com/bmantoni/thematic-evolution-ai-video-generator/actions/runs/49805837783) registered the original feedc8f image as the default after CPU rehearsal. Issue #60 covers the newer engine, feature-specific assets and coexistence on Modal.

[Milestone 13.1](../deploy/proof/releases.md#redux-inventory) stages the pinned Redux test inputs in future builds and prepares an owner-approved transfer into a distinct inventory-specific Volume. Existing releases remain compatible. No live transfer, additional mount or updated release is implied by this preparation.

[Transfer 49928496838](https://github.com/bmantoni/thematic-evolution-ai-video-generator/actions/runs/49928496838) verified both Redux weights in visualizer-redux-c45861b95a200afa. Milestone 13.2 adds the [candidate deployment path](../deploy/proof/releases.md), two read-only inventories and CPU discovery of the extended graph. The baseline retains its original digest and single inventory. Live candidate registration, default promotion and GPU testing are distinct operations.

[V2 promotion](https://github.com/bmantoni/thematic-evolution-ai-video-generator/actions/runs/50011018229) retained V1 for existing jobs. [The Redux run](https://github.com/bmantoni/thematic-evolution-ai-video-generator/actions/runs/50014256631) passed and the owner approved the visual result. Check engine-releases/registry.json for the live default. The current workflow supports packaged boards. [Issue #69](https://github.com/bmantoni/thematic-evolution-ai-video-generator/issues/69) tracks new inputs and higher resolutions.

### Offline verification

Run `python -m unittest discover -s tests` from the repository root. The [model inventories](../deploy/models/) pin the weights used by provisioning and rendering. The image builder preserves the original Redux inventory path inside the engine so existing releases keep their identity.

### Candidate integration checks

The build context and Docker copy list must include every local top-level renderer import.

The release registry retains the pre-resolution Redux file set. Adding a staged dependency to new builds must leave existing content-addressed releases and their defaults readable.
