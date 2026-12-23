# Check your storyboard and images on Windows

On Linux or WSL 2, use [the native checker](linux.md#run-an-offline-check) without Docker. On Windows you can use `.\visualizer.cmd check --bundle $bundle` with the checker image built below. Add `--create-manifest` for a new folder.

For everyday use, [render a folder directly](../README.md#run-a-checked-bundle-locally-or-on-modal). The render command prepares a manifest in memory. Use the separate check below to save a manifest for future comparisons.

Use this check to catch missing images, incompatible dimensions or a storyboard that exceeds the render limits. It creates a file called `manifest.json` so you can tell if anything changes later.

**The check runs locally.** When your files pass, [run your video on Modal](modal.md#render-your-video) or [use your local GPU](../README.md#render-a-unified-storyboard-locally).

## 1. Set up the checker once

Start Docker Desktop with Linux containers. Open PowerShell in the repository folder containing `chain_flux.py`. Paste this command and press Enter.

```powershell
.\tools\check-bundle.ps1 -Build
```

The first build downloads dependencies and prints an image ID starting with `sha256:`. You don't need Python, ComfyUI or a Modal account. Repeat the build if you update the checker.

## 2. Put your files in one folder

In File Explorer, create a local folder outside the repository and OneDrive. Here is an example layout.

```text
C:\Private\bundle\
  board.json
  starter.png
  refs\
    one.png
```

- Save your storyboard as `board.json` in UTF-8. To try a 30-second example, copy [this JSON](storyboards.md#try-a-30-second-storyboard) into the file in a text editor.
- Set `start_image` to the starter filename. Use a [Low, Medium or High starter](storyboards.md#choose-a-size). The example renders at Low and can downsample either larger size.
- Put optional reference images in `refs`. Use forward slashes in the storyboard, as in `"reference_image": "refs/one.png"`. If you have no references, omit the folder. In the example, replace the timeline entry with `{"seconds": 0, "denoise": 0.4}`.

For beat-synced color changes during generation, use a version 2 storyboard with `music.bpm`. A timeline entry can include a pulse like this one.

```json
{"bar": 3, "effects": [{"stage": "pre_flux", "effect": "hue_pulse", "strength": 18, "attack_beats": 1, "decay_beats": 4}]}
```

Keep **all** effects in this one storyboard. Use `"stage": "pre_flux"` on hue and saturation pulses that should change subsequent frames. Leave out the stage for finishing effects like bloom. Both the local and Modal commands apply recurring music rules and exclusions. The CLI saves the clean video and applies any scheduled finishing effects locally.

Keep machine-specific paths out of the bundle. Pass the RIFE executable through `--rife` and choose a new output folder with `--output`. Rebuild the Windows checker after upgrading from a version that required separate storyboards.

## 3. Check the folder

In the same PowerShell window, replace the quoted path with your folder and run the command below. Keep the quotes. Leave the files unchanged while it runs.

```powershell
.\tools\check-bundle.ps1 -Bundle 'C:\Private\bundle' -CreateManifest
```

On success, you'll see a new `manifest.json` in the folder and this message in PowerShell.

```text
Simulated upload, selection and repeat passed. No remote upload or render.
```

**Already have a manifest?** Run this shorter command to check that the files still match it. The checker leaves your files unchanged.

```powershell
.\tools\check-bundle.ps1 -Bundle 'C:\Private\bundle'
```

Ready to render? [Start your cloud render](modal.md#render-your-video).

## Troubleshooting

| Problem | What to try |
| --- | --- |
| PowerShell can't find the script | Open PowerShell in the folder containing both `tools` and `chain_flux.py`. |
| Docker can't find the image | Start Docker Desktop and repeat step 1. |
| Manifest already exists | Omit `-CreateManifest` to check the existing files. |
| You edited the storyboard or replaced an image | Copy the updated files into a new folder without the old manifest. Run step 3 again. |
| An image is missing or unused | Check filenames and paths. Remove extra files. Each reference must be used by at least one generated frame. |
| The storyboard exceeds the limits | Try 30 seconds at 4 generated frames per second and 24 output frames per second, at 1536 × 864 or smaller. See [all limits](rendering-internals.md#private-preflight-limits). |
| Windows reports a link error | Use ordinary file copies on a local NTFS drive. Avoid links and synced folders. |
