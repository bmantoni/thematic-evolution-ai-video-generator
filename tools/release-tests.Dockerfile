FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends git ffmpeg \
    && python -m pip install --no-cache-dir --only-binary=:all: Pillow numpy opencv-python-headless
USER 65534:65534
WORKDIR /tmp
