# Storyboards by release

## Porcelain Passage · v2.0.0

[Watch the film](https://youtu.be/X_WO8QgdEOU) · [Open the storyboard](porcelain-passage.json) · [Wolf starter](starters/wolf1.png) · [Run it from the README](../README.md#try-the-porcelain-passage-reference-storyboard)

The two-minute example uses 30 four-second shots. Follow the first morph at 0–4 seconds, the forest growing from the river at 44–52 seconds and the final return through the eye at 112–120 seconds. The prompt describes the porcelain relief so the wolf is the only required image. The original production used additional guides and pinned its last image. Your render will vary.

To change the action while keeping the same proposed images, edit a `transformation` sentence. Change the arrival `prompt` to search for a different destination. Specifying `transition_seconds` preserves the original rhythm. For a new story, leave the value out to allow longer transformations.

## Earlier releases · v1

Open **one** JSON file to see a complete storyboard. The versions show when each style or capability appeared. Use the [v1 renderer](../LEGACY.md) to try them. The `storyboard_version` field describes the file format, so several releases use the same value.

| Release | Storyboard | What to look for |
| --- | --- | --- |
| v1.4 | [Wolf → spiral → cavern](storyboard_wolf.json) · 16 s | Describe three scenes. The engine manages the transitions, reference strength, stabilization and movement within each scene. |
| v1.3 | [Ceramic panels](storyboard_ceramic_panels.json) · 30 s | A short, bundle-ready adaptation of *Miles From Mars* with explicit resolution, reference changes, feedback pulses and post effects. |
| v1.2 | [Miles From Mars](storyboard_miles_from_mars.json) · 2 min | The full 130 BPM production with timed Redux conditioning and luminance matching. |
| v1.1 | [Luminous Seed](storyboard_unified_134bpm.json) · 5 min 1 s | A unified 134 BPM timeline with manual prompts, denoise, camera motion and musical effects. |
| v1.0 | [FLUX zoom](storyboard_flux.json) · 10 s | The original single-prompt recursion with seed variation and adaptive denoise. |

The [starters](starters/) are the first images. Optional [Redux references](../references/) guide a later transformation. You can see the [manual wolf example](../docs/examples/wolf-valley-forest.json) alongside its [eight-bar walkthrough](../docs/storyboard-authoring.md#eight-bars-from-a-wolf-to-a-forest). It tells a different story from the three-scene wolf.

## Try the wolf

After [setting up Python on Linux or WSL](../docs/linux.md#install-once), run these commands in Bash **from the repository root**. They create a fresh folder containing just the wolf storyboard, starter and reference. The CLI expects one `board.json` per bundle. Keep the sample library separate from the files you send to a renderer.

```bash
bundle=$(mktemp -d "$HOME/wolf.XXXXXXXX")
mkdir "$bundle/starters" "$bundle/references"
cp samples/storyboard_wolf.json "$bundle/board.json"
cp samples/starters/wolf1.png "$bundle/starters/"
cp references/fractal_colors_1.jpg "$bundle/references/"
echo "$bundle"
```

For an offline file check without ComfyUI, RIFE or a GPU, run this once on the fresh bundle.

```bash
./visualizer check --local --bundle "$bundle" --create-manifest
```

The manifest records the files you checked. If you want to edit your storyboard, skip that step and work in a fresh bundle without a manifest. The render command checks the current files automatically.

## Try ceramic panels instead

From the repository root, use these commands instead of the wolf setup. The public starter is 1024 × 576, so the example renders at that size. The release trial used a larger personal starter.

```bash
bundle=$(mktemp -d "$HOME/ceramic.XXXXXXXX")
mkdir "$bundle/starters" "$bundle/references"
cp samples/storyboard_ceramic_panels.json "$bundle/board.json"
cp samples/starters/ceramic_panels.png "$bundle/starters/"
cp references/fractal_colors_1.jpg references/iridescent_bubbles.jpg "$bundle/references/"
echo "$bundle"
```

## Preview or render your choice

With [RIFE configured](../docs/linux.md), use the same terminal and choose one target. Both checks leave the GPU idle. The Modal check reads public release metadata.

```bash
./visualizer render --local --bundle "$bundle" --check
```

```bash
./visualizer render --modal --bundle "$bundle" --check
```

To start, follow the [render guide](../LEGACY.md#3-preview-and-render). The wolf needs Redux weights for the spiral. [Local CPU CLIP](../docs/storyboards.md#check-whether-the-destination-arrived) is optional. The v1.4 Modal engine includes it. The last cue uses seed `204039` from the alternate ending. A fresh render starts from the wolf and can develop differently.

## Explore earlier formats

The first three releases use direct renderer files with their own output folders. The two longer productions exceed the cloud bundle limits. From the repository root, print a plan with Python. Choose one line.

```bash
python chain_flux.py --storyboard samples/storyboard_flux.json --dry-run
python chain_flux.py --storyboard samples/storyboard_unified_134bpm.json --modulate --dry-run
python chain_flux.py --storyboard samples/storyboard_miles_from_mars.json --modulate --dry-run
```

See [the local rendering instructions](../LEGACY.md#render-a-unified-storyboard-locally) for generation. [More examples](../docs/examples/) illustrate camera easing, musical timing and post-processing.
