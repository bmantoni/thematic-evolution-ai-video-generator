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
