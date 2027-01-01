# Deploy and select a visualizer engine

## Package an application release

Apply the [featured production checklist](../../docs/release-example.md) before publishing. The commands below describe the v1 release registry.

Keep the promoted default separate from version names. Append the tag and tested release digest to `engine-versions.json`, update `RELEASE-NOTES.md` and commit the reviewed client changes. Preserve older mappings. The application commit can include client changes after deployment. The engine files must still match the registered image.

Run the following from the checkout root with Python 3.12, requirements.txt dependencies, FFmpeg, Git and Internet access. Replace the version and choose a new output path.

```powershell
Get-Content tools/release-tests.Dockerfile -Raw | docker build -t visualizer-release-tests:local -
python -m tools.package_release v1.3.0 --output ../releases --test-image visualizer-release-tests:local
```

Run these PowerShell commands on Windows with Docker Desktop running. On Linux with all test dependencies installed, omit the image build and the `--test-image` option. The command archives committed files from HEAD (or `--ref <commit>`). It checks engine hashes against GitHub, extracts a temporary copy, runs unittest discovery and checks the sample plan. It prints the ZIP checksum for the release page. Tag the printed commit and attach the tested ZIP to the GitHub release. Publishing and promoting are separate owner actions.

## Engine file inventories

The manifest version describes which files the image contains. Use the release ID or application version to select an engine.

| Manifest | Files | Selection |
| --- | --- | --- |
| Original packaged examples | Historical inventory for each image | Retained for their existing jobs |
| 2 | 24 files, including private bundle support | v1.3.0 remains selectable with the updated CLI |
| 3 | The same 24 paths plus scene timing, readiness, selection and adaptive holds | Scene jobs require both `private_jobs` and `clip-b32-v1` |

The builder maps the two boards in `deploy/proof/fixtures/` and the shared starters in `samples/starters/` to their original paths inside the image. Keep the embedded paths and digests in those fixtures intact. The builder copies the four named Python modules from `tools/`. It excludes offline reports, experiment data and local model caches. Validate historical images with their original inventory. Publish a compatible client before promoting a new manifest format. Verify old and new release IDs, restore the original default in an offline copy, and confirm that existing pins still name their original images.

The CLI pins the matcher and worker together. Releases without the matcher keep the previous worker archive so their saved jobs still pass the runner hash check. Scene-capable releases use the extended archive for all jobs and delegate ordinary boards to the original worker.

## Engine deployment

A push to main makes a revision available to review. It starts no build or render. These workflows are for the four-frame render tests in `visualizer-dev`. The original rehearsal, GPU proof and benchmark keep their historical image. The release workflow packages the new Redux and precision modules. The optional Redux test exercises both references and measures luminance correction.

## Register or promote an engine

1. Copy the full SHA of reviewed main. Confirm the protected `modal-dev` environment, remaining budget, and existing private model and output Volumes. See the [cost and authorization controls](README.md#manual-build-review). Keep the limits confirmation unchecked if the controls are insufficient.
2. Open **Actions → Deploy Engine → Run workflow** on main. Enter that SHA and choose a target from the table below. Use `candidate` for review before promotion. Confirm only the selected action and authorized CPU work.
3. Read the summary and save the 64-character release ID. Check Modal for a stopped sandbox and review usage. A passing rehearsal confirms the files, loopback server, nodes, model menus, read-only mount and receipt. GPU compatibility and creative behavior require a separate render.

| Target | Effect |
| --- | --- |
| `candidate` (preselected) | Build or reuse the image, rehearse it and register its release ID. Requires an existing default and leaves it unchanged. |
| `build` | Stage committed files from the exact reviewed SHA, build or reuse the CPU image, rehearse it and promote on success. |
| `baseline` | Rehearse and select the original `feedc8f` image without rebuilding. This can initialize the registry. |
| Full release ID | Rehearse and promote a registered candidate or restore a retained release as default. No source change or rebuild is required. |

A build has a 19-minute step limit. The single CPU sandbox has a six-minute limit. The first successful promotion creates the data-only `engine-releases` branch, including the [baseline manifest](baseline.json) reconstructed from [the original build](https://github.com/bmantoni/thematic-evolution-ai-video-generator/actions/runs/49689641364). The release ID hashes the manifest, which records the engine commit, image, context digest, file digests including the dependency lock, and the compatible model Volume and receipt. V1 uses the original four weights. The updated image pins the additional Redux inventory in its release and render bindings. The runner compares both remote receipts with their reviewed manifests before requesting a sandbox. Inside the sandbox, the worker checks the read-only mounts, receipts, file sizes and packaged assets. ComfyUI sees the original models at /work/models and discovers the two extra loader folders via an explicit search path under /work/redux.

The CPU check uses the image's Redux branch builder to inspect all 15 graph nodes and six model choices over loopback. It submits no prompts. A successful candidate summary records the release ID, image ID, commit and extension receipt. Confirm that registry.json still names the previous default. Later, use the full candidate ID after separate approval to promote without rebuilding. The default render continues to use the original four-frame storyboard.

The branch contains only `registry.json`. Restrict writes to trusted automation and protect it against deletion and force pushes. The metadata jobs require permission to fast-forward that branch. They receive no Modal secrets. Compute jobs use read-only repository access. Registration and promotion each use a single Git commit. Only promotion changes the default. A failed build, missing receipt or competing update stops promotion. Review the current branch and any candidate image before a new dispatch. Never force the pointer forward to resolve a conflict.

## Start or continue a render

Open **Actions → Render with released engine** on reviewed main. Enter the full workflow SHA and one target. Each dispatch requires new owner approval for one L40S under the [existing limits](README.md#private-gpu-proof). Use the numeric Actions run ID for continuations.

| Target | Effect |
| --- | --- |
| `default` | Select the current release when the pin job runs. A queued request has no reservation. |
| Full release ID | Select that retained release without changing the default. |
| `redux:DIGEST` | Run the packaged ceramic storyboard on a compatible release. Requires a full release ID and a fresh run. |
| `pause:DIGEST` | Supply the full release ID. Stop after two committed frames, verify them from storage and skip video decoding. |
| `retry:12345` | Start fresh with the exact binding of released render 12345. |
| `resume:12345` | Restore the sealed checkpoint from released render 12345 with its original binding. |

Before compute, the pin job records the root run, release digest, storyboard digest and model inventory digest. The worker and decoder receive the selected manifest directly. Later milestones must carry the original run ID and reuse its binding. A continuation never selects a replacement default. Keep the same storyboard, graph, starter, model inventory and checkpoint format compatible across workflow changes. A missing or incompatible pin stops execution.

The renderer writes locally. On renderer exit, including handled failures after initialization, the worker copies approved checkpoint files to the private output Volume under `issue-39-<run-id>/checkpoint/`. It writes `binding.json` last with file hashes. A hard stop can leave no usable snapshot. A resume verifies the binding and hashes, restores into a fresh directory and invokes the engine's native resume checks. A partial or corrupted checkpoint can require an explicitly authorized retry. No earlier output is replaced. Pre-registry proof runs do not have bindings.

### Test coexistence and rollback

1. Record the default V1 and candidate V2 digests from `registry.json`. Obtain approval for the sequence and final default. Check usage and shutdown between runs. Stop on failure and report the current default before any further action.
2. Render `pause:<V1 digest>` and save the run ID and both frame hashes from the `PAUSED` log entry. A paused run has no preview.
3. Deploy the V2 digest. Confirm that only the default changed. Render `resume:<paused run ID>` and check the `RENDERED` entry for the V1 image, original root, two preserved hashes and four final frames. The runner verifies the checkpoint before compute and compares the restored prefix after rendering.
4. Render `default` and check for the V2 image, both inventories, a new root and a decoded preview. These runs use the same storyboard. Compare hashes as evidence of output identity. Different engine versions may produce different pixels.
5. Deploy the V1 digest. Verify V1 resolves as default, both releases remain available and all three pins are unchanged. Restore V2 only if authorized. Each switch uses the existing image and one CPU rehearsal.

Retain the branch history, images, read-only model Volume, pinned inputs and output directories while any render can resume or any release might be restored. A manifest cannot recreate a deleted image. Obtain owner approval before cleanup. If the branch disappears unexpectedly, restore it from a trusted copy before deploying again. No automated deletion, publication or paid retry is configured.

## Redux inventory

[Provision model weights](README.md#model-transfer-review) verifies the four base weights first and then these two weights in their own Volume. V1 continues to use only the original four. V2 mounts both inventories read-only.

| Destination | Bytes | Source and access |
| --- | ---: | --- |
| `style_models/flux1-redux-dev.safetensors` | 129,063,232 | [Black Forest Labs FLUX.1 Redux](https://huggingface.co/black-forest-labs/FLUX.1-Redux-dev), gated FLUX.1 dev non-commercial license |
| `clip_vision/sigclip_vision_patch14_384.safetensors` | 856,505,640 | [Comfy-Org SigCLIP](https://huggingface.co/Comfy-Org/sigclip_vision_384), Apache 2.0 |

1. Check that the account behind the existing Modal `huggingface` secret has accepted the Redux terms and that its token can read that repository. The FLUX.1 base model has a separate gate. Keep the token in Modal.
2. Review the [inventory](../../deploy/models/redux-model-sources.json) and remaining budget. At [Modal's published rates](https://modal.com/pricing), two fully active CPU cores and 2 GiB for 600 seconds cost about $0.055. Keeping 985,568,872 bytes costs about $0.083 per month at $0.09/GiB-month. Estimates exclude runner charges and other usage. The workspace limit is monthly.
3. Use **Provision model weights** on reviewed main after approval for both inventories. The Redux stage has a ten-minute CPU limit and mounts only `visualizer-redux-c45861b95a200afa` in `visualizer-dev`.
4. Check for a stopped sandbox and compare the Actions summary with the expected receipt SHA-256 `c45861b95a200afafbaf3201c802e86c11e7e3ffbead4ee1be1288921fe0c600`. The Volume name uses the first 16 characters. The worker verifies the complete digest, streams from the pinned revisions, verifies both files again from disk and writes verified.json last. A complete Volume can be verified without another download. If interrupted, inspect the Volume before requesting a retry. Never overwrite partial data.

V2 includes the inventory metadata, ceramic starter, two specific JPEGs and [one-second storyboard](fixtures/storyboard_redux_proof.json). Their file digests enter the image context. The weights remain outside the image. The fixture refers to files by their paths inside the worker. From the repository root, use Bash to stage the committed files in a temporary directory and inspect the plan offline.

```bash
scratch=$(mktemp -d)
python tools/stage_proof_image.py "$scratch/worker"
(cd "$scratch/worker" && python -B chain_flux.py --storyboard samples/storyboard_redux_proof.json --dry-run)
```

Expect four frames with luminance coherence 0.15, fixed seed 12345 and the sequence off, fractal colors at 1.5, iridescent bubbles at 1.4, off. The short fixture compresses reference transitions and omits the full sample's music effects and interpolation.

## Test Redux and luminance coherence

After owner approval, dispatch **Render with released engine** on reviewed main with the target below. This selects the registered V2 image without changing the default.

```text
redux:73d0df78abdc273eac37ab8c1f7f732741bf76d219761f6e8fcbc970569f0720
```

One private L40S runs up to four prompts within 300 seconds for startup, 600 seconds for rendering and 900 seconds overall. The ceramic starter and both JPEGs are inside the existing image. The base and extension inventories stay read-only. This test needs a fresh run because the standard checkpoint export excludes the reference archive. No automatic retry or artifact upload occurs.

Check the render log's RENDERED record against the following sequence. The probe compares uploaded RGB pixels with the packaged references and follows the sampler's positive conditioning path. It checks the measured frame hashes against the private checkpoints.

| Frame | Time | Reference | Strength |
| --- | --- | --- | --- |
| 1 | 0 s | Off | — |
| 2 | 0.25 s | Fractal colors | 1.5 |
| 3 | 0.50 s | Iridescent bubbles | 1.4 |
| 4 | 0.75 s | Off | — |

For each generated image the CPU also computes a control with luminance strength zero using identical camera, blend and chroma inputs. Only the 0.15 result feeds the next frame. The before and after values are the sum of absolute differences between cumulative grayscale distributions and the starter's distribution, in 8-bit gray levels. Smaller is closer. The changed count measures pixels with any RGB difference. This comparison isolates the luminance pass. The reference sequence demonstrates conditioning changes during recursive generation without an independent unconditioned render.

Review preview.mp4 and redux.json under `visualizer-proof-outputs-39/issue-39-<run-id>/` in Modal. Check texture and color transitions at quarter-second boundaries and look for flicker or lost detail. Earlier references can influence the final frame through feedback. Keep #60 open until owner review.
