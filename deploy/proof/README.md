# Private image review for issue 39

Stage the [eleven reviewed files](../../tools/stage_proof_image.py) as described in the [project README](../../README.md#preparing-the-private-comfyui-image). The source directory here is incomplete as a build context. The staged context includes the committed renderer, seed, graph and exact storyboard. It excludes the Git database, environment files, local outputs, weights and credentials.

## Pinned inputs

- Python 3.12.16 on Debian Bookworm slim, Linux amd64 manifest pinned by digest.
- [ComfyUI source](https://github.com/Comfy-Org/ComfyUI/tree/a277b5bf213e8a44fa34817b7770b54f86ef4cea) matching the development installation. Verify the tarball SHA-256 before extraction. If upstream repackages the archive, review the change before updating the digest.
- [PyTorch 2.14.1 and torchvision 0.29.1](https://pytorch.org/get-started/previous-versions/) with CUDA 13.0 user-space libraries. Driver compatibility must be checked on the target GPU later.
- Pillow 11.3.0 for the renderer and FFmpeg 7.0.2 from the Linux imageio-ffmpeg 0.6.0 wheel. The build checks libx264 using a synthetic frame. Independent ffprobe validation belongs on the retrieval runner. The proof skips modulation, interpolation and upscaling, so their optional renderer tools are omitted.

For a reviewed dependency update, copy the pinned upstream requirements into requirements.in above the local constraints. Resolve from the repository root using uv 0.13.15 and review the complete diff.

```sh
uv pip compile deploy/proof/requirements.in --python-version 3.12.16 --python-platform x86_64-manylinux_2_36 --only-binary :all: --generate-hashes --no-header --no-annotate --no-emit-options -o deploy/proof/requirements.lock
python -B -m unittest tests.test_proof_image
```

## Boundaries

A future authorized CPU build may download public source and pinned wheels. It must use the staged directory as the entire context, record the image identity and stop without a worker invocation. No model token, model Volume, GPU, endpoint or Modal credentials belong in the image. The build has no custom entrypoint and runs only import, encoder, source and renderer checks.

Only a separately approved worker may mount private models under /work/models and launch /opt/proof/launch_comfy.py. The launcher disables browser startup, custom nodes and partner nodes, and binds to 127.0.0.1 on port 8188. The offline flag is not a network firewall. The caller still owns readiness checks, unique output paths, timeouts and shutdown. See [Modal's Dockerfile guidance](https://modal.com/docs/guide/existing-images) before integrating the builder.

## Manual build review

The owner must review the exact main commit, the account-wide token exception and the remaining $5 proof target before authorizing any spend. The workflow cannot enforce a per-build dollar cap. Verify acceptable provider controls before checking the bounds confirmation. Leave it unchecked if the required controls are unavailable. The existing workspace limit applies monthly.

After separate authorization, select **Build private proof image** on main, enter the full reviewed commit SHA, confirm the controls and approve one CPU build. Only a first attempt by the repository owner qualifies. GitHub serializes issue 39 jobs. A fresh manual dispatch is a new authorization. Never retry automatically.

1. A read-only checkout supplies the code. The pinned storyboard is fetched separately and checked against its expected hash. The preparation step verifies HEAD and fingerprints the eleven staged files before installing the isolated client.
2. Only the final step receives MODAL_TOKEN_ID and MODAL_TOKEN_SECRET from modal-dev. It rechecks the dispatch and context, then calls [Image.build](https://modal.com/docs/reference/modal.Image) in an ephemeral visualizer-dev App with no functions. The workflow accepts a cached image. It requests no GPU, registry secret, mounted Volume, server, deployment or named image publication.
3. Record the image ID, context digest, commit and run link. Check Modal activity for completion, charges and absence of inference or GPU workers. This check is required before proceeding to model provisioning.

The Actions job is limited to 20 minutes including setup. The client step is limited to 19 minutes. The Dockerfile bounds its individual commands with GNU timeout. Those limits do not cover all remote queueing, base pulls or image finalization. A killed client does not prove the remote builder stopped. On cancellation, timeout or missing summary, inspect visualizer-dev and stop any remaining build before considering a new authorization. Keep raw logs private.

The runner client is independent of the image dependency lock. To update it, review builder.in and run from the repository root with uv 0.13.15.

```sh
uv pip compile deploy/proof/builder.in --python-version 3.12 --python-platform x86_64-manylinux_2_39 --only-binary :all: --generate-hashes --no-header --no-annotate --no-emit-options -o deploy/proof/builder.lock
```

## Model transfer review

The [successful image check](https://github.com/bmantoni/thematic-evolution-ai-video-generator/actions/runs/49689641364) returned im-EouecHAZtLWCcWvbNoapQX. The transfer uses its Python runtime and standard library. It never launches ComfyUI. No laptop files or model bytes cross the GitHub runner.

Before a live transfer, review the exact main commit, the account-wide Modal credential, the remaining proof budget, storage costs and retention. Confirm the huggingface Secret in visualizer-dev contains HF_TOKEN with read access to the licensed repositories. Confirm visualizer-proof-models-39 already exists as a dedicated private v2 Volume. An existing Volume must be empty, contain only empty expected model directories, or match the complete verified inventory. Do not point this job at shared storage.

After separate approval, the owner selects **Provision private proof models** on main, enters the full reviewed SHA and confirms both checkboxes. One dispatch requests one sandbox with one CPU reserved, two maximum, 1 GiB memory reserved and 2 GiB maximum. The sandbox timeout is 30 minutes, the client step 35 minutes and the GitHub job 40 minutes. No application retries or workflow reruns. The monthly workspace limit cannot enforce a per-transfer dollar cap.

The runner writes a fresh 32-byte random probe to the named Volume without overwriting anything. The sandbox resolves /mnt/proof-models and must find a regular probe file with the expected SHA-256 before contacting Hugging Face. Only the mount root may be indirect. The runner removes its own probe on exit. A hard interruption can leave a mount- file behind. Treat an unexpected probe as an incomplete run and inspect it before cleanup.

The sandbox streams four files sequentially into a v2 [Modal Volume](https://modal.com/docs/guide/sandbox-files), verifies every size and digest, syncs the mount, rereads the files and writes verified.json last. After termination the runner checks the persisted receipt. Compare the summary with .engineering/model-sources.json and check the stopped sandbox and usage in Modal. Only a successful check qualifies the Volume for later read-only mounting at /work/models. GPU work requires separate approval.

Background commits can retain partial files. If interrupted, check Modal for a live sandbox and remaining charges. Treat incomplete data as unusable. The workflow refuses to overwrite it. Inspect the dedicated Volume and obtain approval before removing any partial data or retrying. Keep model storage private until the review is finished, then obtain an explicit retention or removal decision. Stopping the sandbox does not delete storage.

The sandbox returns fixed exit categories to GitHub. Check the Actions failure line before inspecting the private Volume. A credential format error, denied access, rejected redirect and incomplete Volume require different corrections. No raw HTTP error, signed URL or token is included. Surrounding whitespace is removed from the token before use. A failed request can leave an empty expected folder. Only these empty folders may be reused without a receipt. Any file, including an incomplete download, still blocks a fresh transfer.
