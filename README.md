# Thematic Evolution, A Musical AI Video Generator

**[Watch Porcelain Passage on YouTube](https://youtu.be/X_WO8QgdEOU)** · 2 minutes · [Open the storyboard](samples/porcelain-passage.json) · [See the starter](samples/starters/wolf1.png) · [How we made the film](docs/hybrid-engine.md)

[![Porcelain Passage shows six Z-Image keyframes turning wolf fur into porcelain, LTX animating the petals, and motion easing smoothing the zoom into a cavern.](docs/porcelain-passage.webp)](https://youtu.be/X_WO8QgdEOU)

*A visualization engine for surreal, psychedelic journeys allowing you to define a high-level storyboard with scenes and transitions, and the engine uses a hybrid architecture with open-weight image and video diffusion models to navigate surreal and abstract imagery, intended to align with song-specific musical structure.*

Describe your visual concept, the BPM of your track and key emotional timings, and work *with* the engine to realize your artistic vision.

Run it completely locally, or hybrid with keyframe generation locally and VRAM-intensive video diffusion on Modal, with the local engine assembling and refining the final product.

| Stage | Where it runs | What you get |
| --- | --- | --- |
| Plan | Local CPU | A shot list, timing and estimated animation cost |
| Discover and review | Local ComfyUI GPU with Z-Image Base, then CPU CLIP | Ranked stills and a browser for choosing keyframes |
| Animate | Modal GPU with LTX | Four-second clips, saved as they complete |
| Finish | Local FFmpeg and RIFE | A single film with smoother camera motion and transitions |

**Coming from v1?** [Keep existing projects running](docs/migration-v2.md) or [start a new hybrid film](#setup-instructions). For the earlier renderer, see the [v1 guide](LEGACY.md).

## Implementation Details

Frame generation uses a combination of recursive inputs from previous frames, your text prompts, deterministic transformations, and a novel implementation of reference image conditioning - **A reference can shape a transformation without dictating its layout.** Inspired by [*Untwisting RoPE*](https://arxiv.org/abs/2602.05013). Using [shared attention in ComfyUI](https://github.com/BigStationW/ComfyUi-Untwisting-RoPE/tree/99e4c57d515c62d31c233edc9a85d2cc78ac52b9) to let Z-Image borrow visual features from a second image. Adjusting rotary positional embeddings (RoPE) reduces the tendency to copy features at matching coordinates. For example, a reference can supply the look of glazed porcelain while the curves of a wolf’s muzzle guide the shape of the spirals.

[![Hybrid pipeline showing storyboard inputs, Z-Image discovery, CLIP ranking, LTX animation, local finishing and artist controls at each stage.](docs/hybrid-architecture.svg)](docs/hybrid-architecture.svg)

**We apply the reference only to the first candidate in each search.** Each new still then becomes the input for the next, giving the forms room to evolve. You can choose which intermediate images to keep and where to stop. The public *Porcelain Passage* storyboard describes the glaze in words, so you can try it with just the wolf portrait.

The hybrid engine combines **open-weight diffusion models** with **deterministic image processing**. You can run the entire pipeline locally on a capable GPU, or keep discovery local and send animation to a remote GPU on Modal. The engine measures image detail to help select keyframes. A shot director schedules the chosen guides for LTX. After animation, motion analysis guides camera easing and reframing.

The last frame of each shot starts the next. A new transition can trigger another keyframe search. When the story stays in the same scene, LTX can animate that frame directly from your description of what moves.

## Setup Instructions

1. **Local CLI.** [Install Python 3.12 and FFmpeg on Linux or WSL](docs/linux.md#install-once). In the activated environment, run `python -m pip install -r requirements-hybrid.txt` from the project root. You can already preview the example below without a GPU or credentials.
2. **Local keyframes.** [Install ComfyUI and download the three Z-Image files](docs/hybrid-models.md#discovery). Run `python -m tools.scene_readiness install` once to download the CPU matcher. Start ComfyUI before generating stills.
3. **Choose where to animate.** For [Modal setup](docs/hybrid-models.md#modal-setup), sign in from the CLI environment and connect to a provisioned workspace. The LTX files stay on Modal. To animate entirely locally, skip Modal and [install the three LTX files](docs/hybrid-models.md#animation) in ComfyUI instead.

**Optional.** Add [reference conditioning](docs/hybrid-models.md#discovery) only for a second reference image. Install [RIFE](docs/hybrid-models.md#animation) for interpolated motion smoothing. Run `./visualizer models` to list file locations and sizes.

## Try the Porcelain Passage Reference Storyboard

Run the blocks below in the same Bash terminal from the project root on Linux or Ubuntu under WSL 2. Activate the [CLI environment](#setup-instructions) in each new session. Make an editable copy outside the checkout. Keep the printed folder path for later sessions. If ComfyUI runs in Windows and the CLI runs in WSL, use a [shared project folder](docs/linux.md#check-the-hybrid-cli).

```bash
project=$(mktemp -d "$HOME/film.XXXXXXXX")
mkdir "$project/starters"
cp samples/porcelain-passage.json "$project/story.json"
cp samples/starters/wolf1.png "$project/starters/"
story="$project/story.json"
echo "$project"
./visualizer plan "$story"
./visualizer produce "$story"
```

Expect 30 shots over 120 seconds at 1792 × 1008 and 24 fps. Both commands run offline. The estimate covers animation compute. Storage and transfer are extra. The [editable example](samples/README.md) follows the film’s timing and uses a prompt in place of a private reference. A fresh render will have its own details.

### Choose the first transformation locally

[Set up Z-Image and the CPU image matcher](docs/hybrid-cli.md#choose-your-setup), then start ComfyUI. Run these commands where the CLI can reach ComfyUI and the matcher. If you use Windows ComfyUI with ranking in WSL, follow the [two-stage instructions](docs/hybrid-cli.md#find-and-review-the-next-destination).

```bash
./visualizer discover "$story" --generate
./visualizer review "$story" --browser
```

Look for a porcelain form that still follows the wolf’s face. Save your choices in the browser and press Ctrl+C in the terminal to close it. New searches use the previous shot’s actual last frame, so you’ll review later transitions as you reach them.

### Animate one shot on Modal

Complete the [Modal setup](docs/hybrid-cli.md#start-only-the-shots-you-chose) first. Preview just the opening four seconds.

```bash
./visualizer produce "$story" --through 4
```

To accept the automatic choices without the browser, run `./visualizer review "$story" --select auto`.

**The next command can spend money.** It privately uploads the required inputs and allows one new LTX shot. Watch the result in `opening/film.mp4` inside your project.

```bash
./visualizer produce "$story" --modal --review --through 4 --execute --max-new-shots 1 --output "$project/opening"
```

To continue, preview the remaining work. The second command below authorizes **up to three more paid shots per invocation**. It reuses completed shots and pauses at each new transition for review. Follow the printed review command, save your choices and repeat the pair when ready. Omit `--review` to accept automatic picks.

```bash
./visualizer produce "$story"
./visualizer produce "$story" --modal --review --execute --max-new-shots 3 --output "$project/cut"
```

If disconnected, use `./visualizer produce "$story" --resume` to retrieve work without starting another job. For [revisions](docs/hybrid-cli.md#continue-or-revise), keep the folder including its hidden files and choose a fresh output name. Local LTX is an [advanced alternative](docs/hybrid-cli.md#start-only-the-shots-you-chose) for capable GPUs.

### Finish the loop locally

When all shots are complete, preview the proposed edits. The second command writes `final/finished.mp4`. Replace the RIFE path with your [local executable](docs/hybrid-cli.md#finish-a-whole-film-automatically). Omit `--loop` for stories that end elsewhere.

```bash
./visualizer finish "$project/cut/film.mp4" --auto --story "$story" --loop --output "$project/preview"
./visualizer finish "$project/cut/film.mp4" --auto --story "$story" --loop --rife /path/to/rife-ncnn-vulkan --output "$project/final"
```

## Tell your own story

- [Describe scenes and transitions](docs/authoring/creative-principles.md) and [write the JSON](docs/hybrid-cli.md#write-the-story). Use seconds or musical bars for arrivals.
- [Check installed models](docs/hybrid-models.md) and review dependencies and licenses.
- [Explore the CLI](docs/hybrid-cli.md) for reference images, intermediate stops, alternative shots and recovery.
- [Open an older project](LEGACY.md) if your board uses `start_image` and `timeline`. Hybrid stories use `starter` and `scenes`.
