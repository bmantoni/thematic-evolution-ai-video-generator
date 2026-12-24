# Linux amd64. CUDA user-space libraries come from the locked PyTorch wheels.
FROM python:3.12.16-slim-bookworm@sha256:1475c4f5b6bcb7d35e57661d6f5d7429ec4041275633c15f2b49350ac898276d
ENV PYTHONDONTWRITEBYTECODE=1 PIP_DISABLE_PIP_VERSION_CHECK=1
WORKDIR /opt/proof
COPY requirements.lock ./
RUN timeout -k 5s 780s python -m pip install --no-cache-dir --only-binary=:all: --require-hashes -r requirements.lock \
    && timeout -k 5s 20s python -m pip check \
    && timeout -k 5s 30s python -c "import torch, torchvision; assert torch.version.cuda == '13.0'" \
    && timeout -k 5s 30s python -c "import os, imageio_ffmpeg; os.symlink(imageio_ffmpeg.get_ffmpeg_exe(), '/usr/local/bin/ffmpeg')" \
    && timeout -k 5s 10s ffmpeg -version | grep -F 'ffmpeg version 7.0.2' \
    && timeout -k 5s 15s ffmpeg -v error -f lavfi -i color=size=64x64 -frames:v 1 -c:v libx264 -f null -
COPY install_comfy.py requirements.in flux-fp16-image-to-image.json ./
RUN timeout -k 5s 120s python install_comfy.py
COPY precision_feedback.py redux_reference.py chain_flux.py checkpoint_store.py storyboard_timing.py storyboard_resolution.py launch_comfy.py ./
COPY render_inputs.py render_settings.py render_validation.py interpolate_frames.py modulate_video.py ./
COPY tools/scene_lifecycle.py tools/scene_readiness.py tools/adaptive_holds.py tools/scene_selection.py tools/
COPY samples/ samples/
COPY references/ references/
COPY .engineering/redux-model-sources.json .engineering/
ENV HF_HUB_OFFLINE=1
RUN timeout -k 5s 30s python -c "import chain_flux, precision_feedback, redux_reference, render_inputs, render_settings, render_validation, interpolate_frames, modulate_video"
# Only the public, digest-pinned CPU matcher is fetched here. Generation is offline.
RUN timeout -k 5s 300s python -m tools.scene_readiness install --image
RUN timeout -k 5s 30s python -c "import tools.scene_lifecycle, tools.adaptive_holds, tools.scene_selection; from tools.scene_readiness import Clip; from pathlib import Path; c=Clip(); assert c.image(Path('samples/seed1.png')).shape == c.text('landscape').shape == (512,)"
RUN timeout -k 5s 30s python chain_flux.py --storyboard samples/storyboard_modal_proof.json --dry-run
RUN timeout -k 5s 30s python chain_flux.py --storyboard samples/storyboard_redux_proof.json --dry-run
