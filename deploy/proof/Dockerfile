# Linux amd64. CUDA user-space libraries come from the locked PyTorch wheels.
FROM python:3.12.16-slim-bookworm@sha256:1475c4f5b6bcb7d35e57661d6f5d7429ec4041275633c15f2b49350ac898276d
ENV PYTHONDONTWRITEBYTECODE=1 PIP_DISABLE_PIP_VERSION_CHECK=1
WORKDIR /opt/proof
COPY requirements.lock ./
RUN python -m pip install --no-cache-dir --only-binary=:all: --require-hashes -r requirements.lock \
    && python -m pip check \
    && python -c "import torch, torchvision; assert torch.version.cuda == '13.0'" \
    && python -c "import os, imageio_ffmpeg; os.symlink(imageio_ffmpeg.get_ffmpeg_exe(), '/usr/local/bin/ffmpeg')" \
    && ffmpeg -version | grep -F 'ffmpeg version 7.0.2' \
    && ffmpeg -v error -f lavfi -i color=size=64x64 -frames:v 1 -c:v libx264 -f null -
COPY install_comfy.py requirements.in flux-fp16-image-to-image.json ./
RUN python install_comfy.py
COPY chain_flux.py checkpoint_store.py storyboard_timing.py launch_comfy.py ./
COPY samples/ samples/
ENV HF_HUB_OFFLINE=1
RUN python chain_flux.py --storyboard samples/storyboard_modal_proof.json --dry-run
