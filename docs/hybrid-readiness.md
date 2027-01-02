# Hybrid integration readiness

[Issue #146](https://github.com/bmantoni/thematic-evolution-ai-video-generator/issues/146) · [Release roadmap #157](https://github.com/bmantoni/thematic-evolution-ai-video-generator/issues/157) · [Run a film](hybrid-cli.md#choose-your-setup)

**Decision for 24.7.5.** Proceed to the hybrid migration. Keep v1.4.0 available for existing projects. A working development installation and an offline test pass do not establish that a fresh installation can generate a film or that a commercial service can offer it.

## What has been demonstrated

| Question | Evidence | Remaining check |
| --- | --- | --- |
| Does the story transfer? | An artist approved both the two-minute reference and a different 76-second production. The latter exercised all four transition types, artist review, revision, reuse and local finishing. | Compare an intermediate stop with a direct transition on the same interval if evaluating the creative difference. Only the control flow is covered offline. |
| Can the client run independently? | A disposable source subset ran 127 offline tests without the original renderer, deployment tree, provider credentials or weights. It used the existing Python environment, generated test images and simulated providers. | Repeat on fresh Linux and WSL installations with the release artifact. |
| Can we select a new route without repeating paid work? | The final outward journey used the artist’s route. Its last elaboration reused all 18 earlier shots. A disconnected Modal shot was retrieved without resubmission. | Test interruption during each provider stage on the release candidate. |
| Do we still need local hardware? | The tested split uses local ComfyUI for Z-Image, local CPU CLIP, local or Modal LTX and local RIFE. | Cloud discovery is [proposed](hybrid-engine.md#proposed-modal-discovery). A Windows GPU restart and long paths affected the trial. |
| Does the new path use FLUX or Redux? | The checked workflows load neither the FLUX denoiser nor Redux conditioning. The tool and its model inventory can be inspected separately. | The live installation also contained older weights. Repeat generation with only the required files present. |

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

**Shared code.** The hybrid package uses the musical clock in `storyboard_timing.py`, the matcher in `tools/scene_readiness.py` and the estimator in `tools/compute_estimate.py`. LTX templates, inventory and worker remain in [tools/ltx](../tools/ltx/). Discovery and finishing can read [production decisions](../tools/hybrid/records.py) or [shot receipts](../tools/hybrid/receipts.py) without submitting work. Keep the cut beside its unprocessed film.

**Compatibility.** Keep saved production versions, discovery keys, model identifiers, graph inputs and take paths stable across code moves. Test an existing project before changing them. The supported interfaces are the CLI, documented study commands and saved project formats. Python imports internal to the engine changed in 26.2.

## Model and software review

The installed discovery files matched the SHA-256 values published for [Comfy-Org/Z-Image](https://huggingface.co/Comfy-Org/Z-Image/tree/main/split_files). Links below identify the specific file revisions checked. Record these in a versioned provisioning manifest under 26.3.

| ComfyUI location under `models/` | SHA-256 |
| --- | --- |
| [diffusion_models/z_image_bf16.safetensors](https://huggingface.co/Comfy-Org/Z-Image/blob/b022299fd3c717c0d49e1ffa0cbb26cc82fadf5c/split_files/diffusion_models/z_image_bf16.safetensors) | `996a67d3ff666946b1c25cbc16d1b1918b6cc0ac166309e23fe3b3d830263dee` |
| [text_encoders/qwen_3_4b.safetensors](https://huggingface.co/Comfy-Org/Z-Image/blob/b07c988369999bc63e43df37a7928c5b1ef326e3/split_files/text_encoders/qwen_3_4b.safetensors) | `6c671498573ac2f7a5501502ccce8d2b08ea6ca2f661c458e708f36b36edfc5a` |
| [vae/ae.safetensors](https://huggingface.co/Comfy-Org/Z-Image/blob/b4924d676513e728754668e1813533deabb0c44a/split_files/vae/ae.safetensors) | `afc8e28272cd15db3919bacdb6918ce9c1ed22e96cb12c4d5ed0fba823529e38` |

The same VAE digest appears in the [older FLUX inventory](../deploy/models/model-sources.json). The Z-Image distribution supplies identical bytes. A digest cannot identify where a local copy was obtained or settle the rights attached to it.

| Component | Evidence and outstanding work |
| --- | --- |
| Discovery | [Z-Image Base](https://huggingface.co/Tongyi-MAI/Z-Image), [Qwen3-4B](https://huggingface.co/Qwen/Qwen3-4B) and the Comfy-Org repository list Apache 2.0. Verify provenance and notices for the exact exports, especially the shared VAE. Pin and review RFInversion and UntwistingRoPE separately before enabling optional references in a packaged installation. |
| Ranking | [CPU CLIP export](https://huggingface.co/Xenova/clip-vit-base-patch32) lists MIT. [The installer](../tools/scene_readiness.py) pins the revision and three file hashes. Keep those assets in the interpreter that runs ranking. |
| Animation | [The LTX manifest](../tools/ltx/models.json) pins the checkpoint, text encoder and upscaler. Check the community terms linked from [LTX-2.3 FP8](https://huggingface.co/Lightricks/LTX-2.3-fp8) and [LTX-2.3](https://huggingface.co/Lightricks/LTX-2.3). Review the [encoder export](https://huggingface.co/Comfy-Org/ltx-2) and [Gemma terms](https://ai.google.dev/gemma/terms) independently. |
| Runtime and finishing | Review the exact [ComfyUI build](https://github.com/Comfy-Org/ComfyUI/blob/master/LICENSE), custom nodes, [RIFE executable](https://github.com/nihui/rife-ncnn-vulkan/blob/master/LICENSE), interpolation weights, Python packages and FFmpeg build before bundling. Track the executable and model separately. |

## Release handoff

1. **26.1–26.2.** Put the two setup paths in the primary walkthrough. Keep legacy commands and fixtures. Check long Windows paths, missing components and interpreter boundaries before spending.
2. **26.3–26.4.** Record revisions, checksums, sources, notices and terms separately for running locally, redistributing artifacts and commercial hosting. Keep weights out of the ZIP. Provision and validate hybrid assets separately from the legacy stack. Bind a deployment to its model inventory.
3. **26.5–26.6.** Validate on clean machines and a separate candidate. Rehearse review, limits, reconnect, selective regeneration and finishing. Check the old release remains selectable. Verify the ZIP and rollback path before seeking approval to publish or promote.
