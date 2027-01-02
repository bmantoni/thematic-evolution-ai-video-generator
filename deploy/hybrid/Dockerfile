# Linux amd64. Reuse the tested ComfyUI wheel set in a dedicated LTX image.
FROM python:3.12.16-slim-bookworm@sha256:1475c4f5b6bcb7d35e57661d6f5d7429ec4041275633c15f2b49350ac898276d
ENV PYTHONDONTWRITEBYTECODE=1 PIP_DISABLE_PIP_VERSION_CHECK=1 CC=gcc CXX=g++
WORKDIR /opt/ltx
COPY requirements.lock ./
RUN timeout -k 5s 180s apt-get update \
    && DEBIAN_FRONTEND=noninteractive timeout -k 5s 360s apt-get install -y --no-install-recommends gcc g++ libc6-dev binutils
RUN timeout -k 5s 780s python -m pip install --no-cache-dir --only-binary=:all: --require-hashes -r requirements.lock \
    && timeout -k 5s 20s python -m pip check \
    && timeout -k 5s 30s python -c "import torch, torchvision, triton; assert torch.version.cuda == '13.0'"
COPY install.py ./
RUN timeout -k 5s 120s python -I install.py
COPY worker.py single.json pair.json ltx.py preview.py wolf1.png porcelain-passage.json models.json ./
ENV HF_HUB_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1
