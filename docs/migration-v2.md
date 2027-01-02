# Moving from v1 to v2

**Already rendering a film?** Keep its original folder, virtual environment and checkout. Resume it with the version that created it. A v1 bundle, checkpoint or branch cannot serve as a v2 production record. Extract v2 into a new folder alongside v1.

| What you want to do | Where to start |
| --- | --- |
| Finish an existing FLUX storyboard | Use the [v1 guide](../LEGACY.md) and your original model files. For a cloud bundle, select `--release v1.4.0` or its original version. Choose `legacy` in GitHub Actions. |
| Create a hybrid film | Copy the [two-minute storyboard](../samples/porcelain-passage.json) and [starter](../samples/starters/wolf1.png) following the [README walkthrough](../README.md#try-the-porcelain-passage-reference-storyboard). |
| Revisit an idea from a v1 timeline | Bring the starter and prompts into a new storyboard. Describe each destination, the change into it and the movement you want there. See [writing scenes](hybrid-cli.md#write-the-story) for timing and examples. |
| Continue a hybrid preview project | Back up the whole project, including hidden files. Keep the storyboard, production JSON, discovery folder and `.visualizer/` together. Preview with `./visualizer produce STORY.json` to see what can be reused. |

## Start with a separate client

Run the following in Bash on Ubuntu 24.04 or WSL 2 from the extracted v2 folder. Install [Python 3.12, venv and FFmpeg](linux.md#install-once) first. If your ZIP extractor dropped execute permissions, run `chmod +x ./visualizer` once.

```bash
python3 -m venv ~/.venvs/visualizer-v2
source ~/.venvs/visualizer-v2/bin/activate
python -m pip install -r requirements-hybrid.txt
python -m pip check
./visualizer plan samples/porcelain-passage.json
./visualizer produce samples/porcelain-passage.json --through 4
```

Expect 30 shots and a cost estimate for one shot. No credentials or weights are needed for this preview. Activate the same environment each time you open a new terminal.

## Choose your models

1. **Discover locally.** Install the [three Z-Image files](hybrid-models.md#discovery) in ComfyUI. Install the CPU matcher in the new client with `python -m tools.scene_readiness install`. A second reference image needs the optional RoPE nodes. The public example needs only the starter.
2. **Choose one animation provider.** For [Modal](hybrid-models.md#modal-setup), use the hybrid release ID from your workspace. A v1 deployment alone cannot run LTX. For [local LTX](hybrid-models.md#animation), install its three extra files and choose `--local` instead of `--modal`.
3. **Finish on your computer.** FFmpeg assembles the clips. [RIFE 4.6](hybrid-cli.md#finish-a-whole-film-automatically) is optional for interpolated edits. The engine produces silent video. Add your soundtrack separately.

## Keep a release pinned

The [hybrid version map](../tools/hybrid/versions.json) identifies the tested image and weights through a release digest. If you have access to the project’s original Modal deployment, you can set `VISUALIZER_LTX_RELEASE=v2.0.0` in your shell with `export`. For a different workspace use the exact ID printed by [your deployment](hybrid-deployment.md). Leave `VISUALIZER_LTX_IMAGE` unset when using a release ID. A tag cannot grant workspace access.

To roll back, use the earlier checkout with its corresponding release ID. Operators can [restore the previous hybrid default](hybrid-deployment.md#promote-or-restore-a-release) separately. The [v1 version map](../engine-versions.json) remains independent.
