# Hybrid integration readiness

[Issue #146](https://github.com/bmantoni/thematic-evolution-ai-video-generator/issues/146) · [Release roadmap #157](https://github.com/bmantoni/thematic-evolution-ai-video-generator/issues/157) · [Run a film](hybrid-cli.md#choose-your-setup)

**Decision for 24.7.5.** Proceed to the hybrid migration. Keep v1.4.0 available for existing projects. A working development installation and an offline test pass do not establish that a fresh installation can generate a film or that a commercial service can offer it.

## 26.5 candidate validation

The [reviewed source](https://github.com/bmantoni/thematic-evolution-ai-video-generator/commit/3a7b5e96a3e5e3c6cb89ab4c2a005f26cbb07b0d) matches the tree tested on Linux and WSL. The candidate uses the same LTX volume as the reference production. See [deployment and rollback](hybrid-deployment.md#promote-or-restore-a-release) before changing the default.

| Check | Result |
| --- | --- |
| Fresh Ubuntu 24.04 container | Installed the combined requirements and FFmpeg. The hybrid source subset had no legacy renderer, deployment files, GPU or credentials. The public wolf plan produced 30 shots. All 35 selected tests passed, including artist overrides, job limits, reconnect, selective regeneration, assembly and finishing with simulated providers. |
| Fresh WSL client | A new Python 3.12 environment installed the combined requirements and downloaded and verified all three CPU CLIP assets. All 603 tests passed. The four-second cost preview made no provider requests. |
| Reuse of existing creative work | CPU CLIP reproduced every score and automatic selection for two sets of six saved Z-Image candidates. The 76-second timing plan chose the same 464 source-frame pairs. Eight interpolation fractions differed by less than one trillionth of a frame. |
| Private candidate | [Provisioning](https://github.com/bmantoni/thematic-evolution-ai-video-generator/actions/runs/53290424044) reused the verified volume. The [build and CPU rehearsal](https://github.com/bmantoni/thematic-evolution-ai-video-generator/actions/runs/53290501374) checked the compiler, hashes of the three mounted weights and ComfyUI node availability for both templates. The clean client matched the registered image context, worker, templates and inventory. |
| Legacy compatibility | The live v1 registry still resolved v1.3.0 and v1.4.0. The default was v1.4.0. |
| [Private GPU preview](https://github.com/bmantoni/thematic-evolution-ai-video-generator/actions/runs/53290909862) | One network-isolated L40S animated the public starter in 107.3 worker seconds. The clean client checked the release binding, MP4 checksum and all 96 decoded frames at 1792 × 1008 and 24 fps. A separate read-only connection retrieved and verified the 97 original PNGs, including the extra endpoint. |

**Boundary of the trial.** This was a standalone animation check. It used the opening description and a single public starter. Full production also uses locally selected guides. We reused the existing model volume and saved discovery stills. First-time cloud transfer, new GPU discovery from a fresh ComfyUI install, a live interruption, paid regeneration and a new RIFE encode were outside the trial. Test the final ZIP separately before publishing. The candidate remains private and unpromoted.

## Earlier production trials

| Question | Evidence | Remaining check |
| --- | --- | --- |
| Does the story transfer? | An artist approved both the two-minute reference and a different 76-second production. The latter exercised all four transition types, artist review, revision, reuse and local finishing. | Compare an intermediate stop with a direct transition on the same interval if evaluating the creative difference. Only the control flow is covered offline. |
| Can the client run independently? | A disposable source subset ran 127 offline tests without the original renderer, deployment tree, provider credentials or weights. It used the existing Python environment, generated test images and simulated providers. | Repeat with the final release ZIP. |
| Can we select a new route without repeating paid work? | The final outward journey used the artist’s route. Its last elaboration reused all 18 earlier shots. A disconnected Modal shot was retrieved without resubmission. | Test interruption during each provider stage on the release candidate. |
| Do we still need local hardware? | The tested split uses local ComfyUI for Z-Image, local CPU CLIP, local or Modal LTX and local RIFE. | Cloud discovery is [proposed](hybrid-engine.md#proposed-modal-discovery). A Windows GPU restart and long paths affected the trial. |
| Does the new path use FLUX or Redux? | The checked workflows load neither the FLUX denoiser nor Redux conditioning. The tool and its model inventory can be inspected separately. | The candidate animation used the dedicated LTX volume. Fresh local Z-Image generation remains a separate check. |

## Ownership and dependencies

The [launcher](../visualizer) selects the engine before loading it. Use `render STORY.json` for a hybrid chapter and `render --bundle DIRECTORY` for v1. The [v1 command handler](../tools/legacy_cli.py) retains the released bundle, job, branch and storage paths. Keep `chain_flux.py` and the v1 source inventory in place. Older bundles, launchers and deployment records depend on them.

| Component | Input and responsibility | Output |
| --- | --- | --- |
| [Story](../tools/hybrid/story.py) and [timing](../tools/hybrid/timing.py) | Compile scene arrivals, musical cues and relative image paths. | Four-second shot plan with content identifiers. |
| [Discovery](../tools/hybrid/discovery/) | Generate a sequence of stills, rank it and save browser decisions separately from proposals. | Selected stills and a destination for the current transition. |
| [Direction](../tools/hybrid/direction.py) | Combine scene intent, incoming motion and chosen guides. | Motion prompt, guide times and strengths. |
| [Production](../tools/hybrid/production/) | Check for reusable takes, enforce per-command limits, pause for review and resume at verified endpoints. | Saved jobs, verified shots, assembled MP4 and cut record. |
| [Providers](../tools/hybrid/providers/) | Build workflows and communicate with local ComfyUI or Modal. Use the saved provider on reconnect. | Generated images or a shot receipt and frames. |
| [Finishing](../tools/hybrid/finishing/) | Measure the assembled film, preserve cues and apply optional camera and cadence adjustments. | A local timing plan and, with RIFE, a separate finished MP4. |

**Shared code.** The hybrid package uses the musical clock in `storyboard_timing.py`, the matcher in `tools/scene_readiness.py` and the estimator in `tools/compute_estimate.py`. LTX templates and worker remain in [tools/ltx](../tools/ltx/). Discovery and finishing can read [production decisions](../tools/hybrid/records.py) or [shot receipts](../tools/hybrid/receipts.py) without submitting work. Keep the cut beside its unprocessed film.

**Compatibility.** Keep saved production versions, discovery keys, model identifiers, graph inputs and take paths stable across code moves. Test an existing project before changing them. The supported interfaces are the CLI, documented study commands and saved project formats. Python imports internal to the engine changed in 26.2.

## Model and software review

Use the [model and dependency guide](hybrid-models.md) for installation checks, source evidence and licensing questions. The [hybrid inventory](../tools/hybrid/models.json) drives discovery filenames and the ordered LTX provider inputs. Keep the shared CLIP installer aligned through tests. The v1 manifests stay independent.

## Release handoff

1. **26.1–26.2.** Put the two setup paths in the primary walkthrough. Keep legacy commands and fixtures. Check long Windows paths, missing components and interpreter boundaries before spending.
2. **26.3–26.4.** Record revisions, checksums, sources, notices and terms separately for running locally, redistributing artifacts and commercial hosting. Keep weights out of the ZIP. Provision and validate hybrid assets separately from the legacy stack. Bind a deployment to its model inventory.
3. **26.5–26.6.** Validate on clean machines and a separate candidate. Rehearse review, limits, reconnect, selective regeneration and finishing. Check the old release remains selectable. Verify the ZIP and rollback path before seeking approval to publish or promote.
