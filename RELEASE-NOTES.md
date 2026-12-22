# Thematic Evolution AI Video Generator v1.3.0

## Render one storyboard locally or on Modal

- **Choose your GPU.** Use local ComfyUI or a private Modal L40S with the same checked storyboard, starter and reference images. Set the resolution in the storyboard. A native 1536 × 864 image uses the full current cloud pixel allowance.
- **Keep your effects together.** Feedback pulses run during generation. Your computer finishes the video with FFmpeg, optional RIFE interpolation and scheduled effects. Keep the clean export alongside the modulated video.
- **Choose a released engine.** Omit the engine flag for the promoted default or use `--release v1.3.0` to keep this version. The downloadable client reads the public registry without a Git checkout. Selecting a release records the exact engine and model inventories for the job.

## Try the sample

Extract the attached ZIP. From its top-level folder, run these commands in PowerShell with Python 3.12 installed. This checks the included two-minute example without starting generation or uploading anything.

```powershell
python -m pip install -r requirements.txt
python chain_flux.py --storyboard samples/storyboard_miles_from_mars.json --dry-run --modulate
```

For a custom video, follow the [bundle guide](https://github.com/bmantoni/thematic-evolution-ai-video-generator/blob/v1.3.0/docs/rendering.md) and [Modal setup](https://github.com/bmantoni/thematic-evolution-ai-video-generator/blob/v1.3.0/docs/modal.md). Check your plan before adding `--render`. Paid runs require an explicit time limit. A 30-second storyboard at four generated frames per second reaches the current 120-frame limit.

## Updating from v1.2.0

Extract into a new folder. Keep your storyboards, private media and previous outputs. Rebuild the Windows bundle checker using `.\tools\check-bundle.ps1 -Build`. Existing local `chain_flux.py` commands still work. Cloud rendering requires access to the configured Modal workspace. No model weights, credentials or private renders are included.

## Verification

The 30-second Miles From Mars trial on the released engine matched the approved development run across all 120 source images and all 720 decoded frames in both video exports. It used eight scheduled post effects at 24 FPS. The pinned engine was built from [5958471](https://github.com/bmantoni/thematic-evolution-ai-video-generator/commit/5958471b6314712b6b744e5865d77cf4b4b82201). The application tag includes the client and packaging updates.

[Full changes since v1.2.0](https://github.com/bmantoni/thematic-evolution-ai-video-generator/compare/v1.2.0...v1.3.0)
