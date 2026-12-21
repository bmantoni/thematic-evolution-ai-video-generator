# Check your storyboard and images on Windows

Use this check to catch missing images, incompatible dimensions or a storyboard that exceeds the render limits. It creates a file called `manifest.json` so you can tell if anything changes later.

**Your files stay on your laptop.** This command checks them locally. Uploading your own files to Modal is still in development. To make a video today, [render locally](../README.md#render-a-unified-storyboard-locally) or [try an included example on Modal](modal.md#run-a-packaged-preview).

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
- Set `start_image` to the starter filename. For the example, use a 16:9 image such as 1536 × 864. [Choose a resolution](storyboards.md#choose-a-size) that fits your starter.
- Put optional reference images in `refs`. Use forward slashes in the storyboard, as in `"reference_image": "refs/one.png"`. If you have no references, omit the folder. In the example, replace the timeline entry with `{"seconds": 0, "denoise": 0.4}`.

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
