# Linux and WSL 2

Use Ubuntu 24.04 with Python 3.12 for the CLI, input checks, rendering plans and video finishing. On Windows, you can keep your files and existing RIFE installation on the Windows drive. The Linux bundle checker runs directly in Python. Docker Desktop is optional for this path.

## Install once

On **Windows**, run these commands in PowerShell. Skip the install command if Ubuntu 24.04 already appears in `wsl --list --verbose`. Use Ubuntu for your work and leave the Docker Desktop distribution alone.

```powershell
wsl --install -d Ubuntu-24.04
wsl -d Ubuntu-24.04
```

Finish Ubuntu's first-launch prompts to create your Linux user. On **native Ubuntu**, start here. Run the following in an Ubuntu terminal from the project folder. For a Windows folder, use a quoted path like `cd "/mnt/c/Projects/My Visualizer"`. For active Linux development, a separate Git clone in your Linux home folder avoids Windows worktree and permission differences.

```bash
sudo apt-get update
sudo apt-get install -y git python3-venv ffmpeg
python3 -m venv ~/.venvs/visualizer
source ~/.venvs/visualizer/bin/activate
python -m pip install -r requirements-linux.txt
python -m pip check
```

Activate that environment in each new terminal. If you extracted a ZIP and its launcher lost execute permission, run `chmod +x ./visualizer` or use `python visualizer`. Use separate virtual environments on Windows and Linux.

## Check the hybrid CLI

Run the two commands below from the project root. Both work without model downloads or credentials.

```bash
./visualizer plan samples/porcelain-passage.json
./visualizer produce samples/porcelain-passage.json
```

You should see 30 shots and a Modal compute estimate. [Make your own working copy](../README.md#try-the-porcelain-passage-reference-storyboard), then [set up discovery, animation and finishing](hybrid-cli.md#choose-your-setup). If you need to share files with Windows ComfyUI, put that copy in a short Windows folder accessible from both systems, such as `/mnt/c/films/wolf`.

## Run an offline check

The following bundle commands and setup examples are for [v1 projects](../LEGACY.md).

Start with the [CLI check for the wolf bundle](../samples/README.md#try-the-wolf). For a frame-by-frame preview of the longer Miles From Mars example, run the following from the project folder in Ubuntu. This prints the plan without ComfyUI, model weights, network access or a GPU.

```bash
python chain_flux.py --storyboard samples/storyboard_miles_from_mars.json --dry-run --modulate
```

For your own [bundle layout](rendering.md#2-put-your-files-in-one-folder), keep your private files outside the repository. Change the first line to your folder. Run the creation command once for a new bundle. If a manifest already exists, skip creation and just check it.

```bash
bundle="$HOME/Videos/my-bundle"
./visualizer check --bundle "$bundle" --create-manifest
./visualizer check --bundle "$bundle"
```

Use `/mnt/c/Users/your-name/Videos/my-bundle` to read a Windows bundle. Keep the original manifest with the files it describes. For a changed storyboard, use a fresh folder. The check never uploads anything.

## Finish video on the GPU

FFmpeg and FFprobe run in Linux. RIFE uses Vulkan, so a working `nvidia-smi` alone cannot confirm that RIFE will use the GPU. Optionally install `vulkan-tools` and inspect `vulkaninfo --summary`. A device named `llvmpipe` is software rendering.

- On native Linux use an executable Linux build of `rife-ncnn-vulkan` with the `rife-v4` directory beside it. Put the executable on PATH or pass its path with `--rife`.
- On WSL with an existing Windows installation, use the path below, adjusted for your installation. The CLI uses `wslpath` to translate RIFE's input, output and model paths. Leave WSL interoperability enabled. Avoid copying the Windows executable into a Linux virtual environment.

```bash
rife="/mnt/c/Tools/rife-ncnn-vulkan/rife-ncnn-vulkan.exe"
./visualizer render --bundle "$bundle" --local --check --rife "$rife"
```

Omit `--rife` when interpolation is off. The render check above does not generate frames. For interactive generation, remove `--check` only when a configured [ComfyUI server](../LEGACY.md#running-locally) is reachable from Ubuntu at `127.0.0.1:8188`. Windows localhost connectivity depends on your WSL network configuration. If the Windows server is unavailable at that address, continue to use `visualizer.cmd` on Windows or start ComfyUI inside Linux. You do not need to expose ComfyUI to your network.

## Use Modal from Ubuntu

For cloud jobs, install the optional client in the active Linux environment. Check the plan first. The client reads public release metadata. Neither the check nor Linux bundle creation requires a Modal login.

```bash
python -m pip install modal==1.7.0
./visualizer render --bundle "$bundle" --release v1.4.0 --check --rife "$rife"
```

When ready, run `modal token new --expires-in 12h` in Ubuntu and complete sign-in for the correct workspace. Keep the token out of the project and bundle. Use the [cloud guide](modal.md#render-your-video) for costs and retrieval. Save your preferences once per computer. The runtime limit below allows the Modal worker up to one hour per job. Set playback length separately in the storyboard. Run the second command for each new bundle. It asks before uploading or starting paid compute.

```bash
./visualizer setup --target modal --modal-max-render-time 3600 --rife "$rife"
./visualizer render --bundle "$bundle"
```

Run `./visualizer setup` to inspect defaults. Settings live in `~/.config/visualizer/settings.json` or under `$XDG_CONFIG_HOME`. On Windows they live under `%APPDATA%/visualizer`. Keep your provider login separate. Use `--output-root` during setup for a different parent folder or `--output` during rendering for a specific new folder.

Model weights remain on Modal. Keep the output folder and request for recovery.

## Development environments

| Component | Where it runs |
| --- | --- |
| Python CLI, plan and bundle checks | Native Linux or Ubuntu on WSL. Windows uses the same launcher logic and Docker for bundle validation. |
| Generation | Local ComfyUI or a pinned Modal image with its own locked CUDA, PyTorch and model dependencies |
| RIFE | Native Vulkan executable, or the Windows executable through WSL |
| FFmpeg, FFprobe and post effects | The client environment |
| Full release tests | [Isolated Linux image](../deploy/proof/releases.md#package-an-application-release) with the pinned test codec |

For a future development container, start with the CPU client, Git, FFmpeg, FFprobe and the offline tests. Keep the checkout and temporary test data separate. Mount private inputs only for explicit personal runs. Keep credentials, CUDA, model weights and GPU access out of the default image. Windows executable interoperability belongs on the WSL host. This setup does not require a container for everyday use.
