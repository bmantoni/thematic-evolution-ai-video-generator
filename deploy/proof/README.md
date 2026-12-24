# Modal engine operations

Stage the [allowlisted files](../../tools/stage_proof_image.py) as described in the [Modal guide](../../docs/modal.md#inspect-the-engine-build-context). The staged context includes the committed renderer, both storyboards and their inputs. It excludes the Git database, environment files, outputs, weights and credentials.

## Pinned inputs

- Python 3.12.16 on Debian Bookworm slim, Linux amd64 manifest pinned by digest.
- [ComfyUI source](https://github.com/Comfy-Org/ComfyUI/tree/a277b5bf213e8a44fa34817b7770b54f86ef4cea) matching the development installation. Verify the tarball SHA-256 before extraction. If upstream repackages the archive, review the change before updating the digest.
- [PyTorch 2.14.1 and torchvision 0.29.1](https://pytorch.org/get-started/previous-versions/) with CUDA 13.0 user-space libraries. Driver compatibility must be checked on the target GPU later.
- CPU ONNX Runtime 1.32.0 for scene matching. The builder downloads two public quantized CLIP encoders and their tokenizer from the [pinned export](../../tools/scene_readiness.py), checks all three SHA-256 digests and runs an image and text through them. The worker checks the files again before starting a scene job. No model download occurs during rendering.
- Pillow 11.3.0 for the renderer and FFmpeg 7.0.2 from the Linux imageio-ffmpeg 0.6.0 wheel. The build checks libx264 using a synthetic frame. Independent ffprobe validation belongs on the retrieval runner. The proof skips modulation, interpolation and upscaling, so their optional renderer tools are omitted.

For a reviewed dependency update, copy the pinned upstream requirements into requirements.in above the local constraints. Resolve from the repository root using uv 0.13.15 and review the complete diff.

```sh
uv pip compile deploy/proof/requirements.in --python-version 3.12.16 --python-platform x86_64-manylinux_2_36 --only-binary :all: --generate-hashes --no-header --no-annotate --no-emit-options -o deploy/proof/requirements.lock
python -B -m unittest tests.test_proof_image
```

## Boundaries

A future authorized CPU build may download public source, pinned wheels and the public scene matcher. It must use the staged directory as the entire context, record the image identity and stop without a worker invocation. No model token, model Volume, GPU, endpoint or Modal credentials belong in the image. The build has no custom entrypoint and runs only import, encoder, source and renderer checks.

Only a separately approved worker may mount private models under /work/models and launch /opt/proof/launch_comfy.py. The launcher disables browser startup, custom nodes and partner nodes, and binds to 127.0.0.1 on port 8188. The offline flag is not a network firewall. The caller still owns readiness checks, unique output paths, timeouts and shutdown. See [Modal's Dockerfile guidance](https://modal.com/docs/guide/existing-images) before integrating the builder.

## Manual build review

The owner must review the exact main commit, the account-wide token exception and the remaining $5 proof target before authorizing any spend. The workflow cannot enforce a per-build dollar cap. Verify acceptable provider controls before checking the bounds confirmation. Leave it unchecked if the required controls are unavailable. The existing workspace limit applies monthly.

After approval, follow [Deploy Engine](releases.md#register-or-promote-an-engine). A read-only checkout supplies both storyboards from the reviewed revision. Each staged input is checked against its expected digest or included in the context digest. Only the build and rehearsal steps receive Modal credentials. Record the image, context, revision and run link.

The verification job allows 32 minutes including setup, with 19 minutes for building and nine for the rehearsal step. A client timeout cannot guarantee a remote build stopped. Check visualizer-dev and stop any surviving work before a new authorization. Keep raw logs private.

The runner client is independent of the image dependency lock. To update it, review builder.in and run from the repository root with uv 0.13.15.

```sh
uv pip compile deploy/proof/builder.in --python-version 3.12 --python-platform x86_64-manylinux_2_39 --only-binary :all: --generate-hashes --no-header --no-annotate --no-emit-options -o deploy/proof/builder.lock
```

## Model transfer review

The [successful image check](https://github.com/bmantoni/thematic-evolution-ai-video-generator/actions/runs/49689641364) returned im-EouecHAZtLWCcWvbNoapQX. The transfer uses its Python runtime and standard library. It never launches ComfyUI. No laptop files or model bytes cross the GitHub runner.

Before a live transfer, review the exact main commit, the account-wide Modal credential, the remaining proof budget, storage costs and retention. Confirm the huggingface Secret in visualizer-dev contains HF_TOKEN with read access to the licensed repositories. Confirm visualizer-proof-models-39 already exists as a dedicated private v2 Volume. An existing Volume must be empty, contain only empty expected model directories, or match the complete verified inventory. Do not point this job at shared storage.

Accept the gated terms for FLUX.1 dev and FLUX.1 Redux and verify token access to both. After approval, select **Provision model weights** on main. Enter the full reviewed SHA and confirm access, costs and the combined transfer. The first-attempt owner dispatch validates both inventories before remote work. It uses two sequential CPU sandboxes with up to two cores and 2 GiB each. The base limit is 30 minutes and the Redux limit is 10 minutes. The runner allows 49 minutes for both and 55 minutes including setup. Total model data is 35,157,790,988 bytes. No GPU is used.

The base Volume must already exist. Only the Redux stage may create its own Volume, `visualizer-redux-c45861b95a200afa`. If base verification fails the second stage never starts. If Redux fails, the base receipt remains available. A newly authorized dispatch verifies completed data in place.

The runner writes a fresh 32-byte random probe to the named Volume without overwriting anything. The sandbox resolves /mnt/proof-models and must find a regular probe file with the expected SHA-256 before contacting Hugging Face. Only the mount root may be indirect. The runner removes its own probe on exit. A hard interruption can leave a mount- file behind. Treat an unexpected probe as an incomplete run and inspect it before cleanup.

Each worker checks its own inventory on a separate v2 Volume, streams missing data only into empty storage, verifies every size and hash, syncs and rereads the files and writes verified.json last. The runner checks each persisted receipt. Compare both digests with the approved inventories and confirm shutdown and usage in Modal. Releases mount these Volumes read-only at /work/models and /work/redux as required.

Background commits can retain partial files. If interrupted, check Modal for a live sandbox and remaining charges. Treat incomplete data as unusable. The workflow refuses to overwrite it. Inspect the dedicated Volume and obtain approval before removing any partial data or retrying. Keep model storage private until the review is finished, then obtain an explicit retention or removal decision. Stopping the sandbox does not delete storage.

The sandbox returns fixed exit categories to GitHub. Check the Actions failure line before inspecting the private Volume. A credential format error, denied access, rejected redirect and incomplete Volume require different corrections. No raw HTTP error, signed URL or token is included. Surrounding whitespace is removed from the token before use. A failed request can leave an empty expected folder. Only these empty folders may be reused without a receipt. Any file, including an incomplete download, still blocks a fresh transfer.

## Private render rehearsal

Each rehearsal or render uses one ephemeral Modal sandbox in visualizer-dev. Only the runner needs the Modal token. The sandbox has outbound networking blocked and receives no Hugging Face secret.

| Resource | CPU rehearsal | GPU proof |
| --- | --- | --- |
| Image | Selected release | Pinned release |
| Workers | One CPU sandbox | One L40S sandbox |
| CPU and memory limits | 2 cores, 8 GiB | 4 cores, 32 GiB |
| Startup | 5 minutes | 5 minutes |
| Render | No generation | Up to 10 minutes |
| Sandbox lifetime | 6 minutes including cleanup | 15 minutes total |
| Automatic retries | None | None |

Deploy Engine rehearses the selected image on CPU. GPU rendering requires its own dispatch. A CPU pass checks discovery only.

### Before dispatch

Review the full main commit and remaining $5 proof target. Confirm the protected modal-dev environment, existing private model storage and permission to create or reuse the dedicated visualizer-proof-outputs-39 Volume. The [published resource rates](https://modal.com/pricing) at review time imply about $0.016 for 360 seconds at two CPU cores and 8 GiB. The GPU profile would be about $0.61 at its listed maximum resources for 900 seconds. These are compute estimates only. Storage persists, GitHub runner charges may apply and the workspace monthly limit does not cap an individual run. Leave the bounds box unchecked if the controls are insufficient.

Use **Deploy Engine** on main for the CPU check. Selecting a retained digest also promotes it on success. Choose candidate to build and register without promotion. GitHub serializes deployments, provisioning and rendering.

### What a pass establishes

1. The runner checks each required receipt and mounts the verified inventories read-only, with a separate writable output Volume at /results.
2. The worker checks image inputs, receipts, read-only access and model file sizes. Provisioning checks full model hashes.
3. The worker reserves a new `issue-39-<run-id>` directory, refuses reuse and starts ComfyUI with CPU mode on 127.0.0.1:8188. Browser startup, custom nodes and partner nodes are disabled. It reads /object_info and checks the exact filenames in the graph's loader menus. No prompt is submitted.
4. After stopping the server, the worker writes and syncs rehearsal.json. The runner reads it back and matches the run ID, revision, image and model receipt digest. Confirm the summary and check that Modal shows no remaining worker. A missing or mismatched receipt means the rehearsal has not passed.

On interruption, inspect Modal activity and stop any remaining sandbox before seeking fresh authorization. Preserve prior job directories. The 25 MiB and seven-day limits apply to later review artifacts. This workflow publishes none.

## Private GPU proof

After approval, use **Render with released engine** on reviewed main. Confirm shutdown of prior workers, storage, budget and one L40S. The Actions job allows 25 minutes including retrieval and verification. The sandbox has a separate 900-second limit including shutdown.

The worker checks the selected image and storage, requires CUDA and runs the pinned renderer under /opt/proof. Completed previews require four frames and a nonempty MP4 up to 24 MiB. The private output folder `visualizer-proof-outputs-39/issue-39-<run-id>` contains the checkpoint, preview, board and manifest. See [targets and continuations](releases.md#start-or-continue-a-render) for the two-frame pause and Redux report.

After sandbox exit, the runner retrieves those files through authenticated Volume access. It checks the storyboard and reconstructs the manifest against the downloaded bytes. A separate step without Modal credentials verifies H.264, 1024x576, 24 FPS, one second and 24 decoded frames. Compare the summary digest with the private preview before review. No GitHub artifact is uploaded.

If a run fails, check the Actions failure category, Modal activity and usage. Stop any surviving sandbox. Preserve partial output for inspection and seek fresh approval before retrying or removing it. A decode or retrieval failure may leave a complete preview on the Volume. Inspect it before considering more GPU time.

## Matched benchmark

The historical benchmark changed only the baseline duration to five seconds with 20 recursive checkpoints and 120 decoded frames. The remote benchmark workflow was retired after [run 49775510174](https://github.com/bmantoni/thematic-evolution-ai-video-generator/actions/runs/49775510174).

For local comparison use a Windows checkout with the feedc8f engine commit available, Python 3.11+, Pillow, FFmpeg and FFprobe. Choose a new directory outside the checkout.

```powershell
python -B tools/local_benchmark.py C:\path\ComfyUI_windows_portable C:\renders\benchmark-20
```

Use the portable NVIDIA installation with the four matching model files. The script verifies model hashes before timing, stages the pinned engine, starts a private server with isolated working directories and stops that process afterward. Allow up to 20 minutes for local rendering. Keep local.json and result/preview.mp4 for comparison. If a run fails, inspect server.log and keep the directory until cleanup is approved.

Compare the first frame separately from the median of frames 2 through 20. Timings include polling, recursive feedback and checkpoint writes. Encoding ends at preview publication. Renderer time includes initialization and process exit. Local total runs from ComfyUI launch through renderer exit. Cloud client_total includes setup, shutdown and authenticated retrieval. Sandbox startup is an estimate across two system clocks. Storage covers writing and syncing the preview, storyboard and manifest. Report GitHub job time separately. Divide reported compute by 20 for average cost per generated frame, or multiply by 12 for a minute made of twelve independent clips. A continuous render amortizes startup differently.
