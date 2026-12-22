FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends git ffmpeg \
    && python -m pip install --no-cache-dir --only-binary=:all: Pillow==13.0.0 numpy==2.5.5 opencv-python-headless==5.1.0.95 ffmpeg-binaries==1.1.0
ENV PATH="/usr/local/lib/python3.12/site-packages/ffmpeg/binaries:${PATH}"
USER 65534:65534
WORKDIR /tmp
