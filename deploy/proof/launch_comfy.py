"""Start explicitly inside a future private worker with models at /work/models."""
import os
import sys

if __name__ == "__main__":
    os.chdir("/opt/ComfyUI")
    os.execv(sys.executable, [
        sys.executable, "main.py", "--listen", "127.0.0.1", "--port", "8188",
        "--base-directory", "/work", "--disable-auto-launch",
        "--disable-all-custom-nodes", "--offline",
    ])
