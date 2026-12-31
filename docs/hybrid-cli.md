# Plan and render a hybrid film

Plan your story, discover stills locally and review them in your browser. You can also [replay a saved production](#bind-and-replay-a-241-production).

## Try the planner

Run from the checkout with Python 3.11+ and Pillow installed. No models, tokens or cloud services are required.

```bash
./visualizer plan docs/examples/hybrid.json
./visualizer discover docs/examples/hybrid.json
./visualizer review docs/examples/hybrid.json
```

The sample has no cached production, so pending shots are expected. Use `--json` with any of these commands for the machine-readable plan. To use the existing renderer, keep using `./visualizer render --bundle ...`.

## Write the story

Start with [the editable example](examples/hybrid.json). Keep image paths relative to the story file.

- Set `starter`, `duration` in seconds, `resolution` as width and height, an overall `style`, and `scenes`. A display `name` is optional.
- Each scene has a `prompt` and one arrival time. Start at zero. Specify `seconds` or a one-based `bar` and optional `beat` with a `music` clock. At 120 BPM in 4/4, bar 3 starts at four seconds. Optional clock settings are `beats_per_bar` and `offset_seconds`.
- Use `transition` on incoming scenes. The choices are `morph` (default), `journey_inward`, `journey_outward` and `evolution`. Add `camera`, `reference` and `elaboration` to describe the movement, visual influence and activity once the scene arrives.
- The planner uses 24 fps and four-second shots. The last four seconds before a cue carry the transformation by default. Increase `transition_seconds` to span more shots. With a cue at 44 seconds and a 12-second transition, the forest starts emerging at 32 seconds. Remaining time before the next transformation is elaboration. Off-grid cues and overlapping transitions are rejected.
- Reference images describe an influence. A guide pins a specific frame. The planner lists each shot's dependency, behavior and cue index. Frame ranges include the start and exclude the end.

## Save a choice

For an existing story in your own workspace, pin an image at an absolute frame using a multiple of eight. For example, frame 72 is three seconds into the film.

```bash
./visualizer discover story.json --guide 72=guides/arrival.png
./visualizer review story.json
```

Repeat `--guide` for additional choices in the same command. The CLI creates `story.production.json` beside the story. It never replaces an existing record. Use `--production alternate.json` on each command for a separate selection. Frame choices on a shot boundary apply to both neighboring shots. No paid work starts when you save. A guide that differs from the archived input requires a new shot. The current planner conservatively marks downstream dependencies pending.

## Find and review the next destination

Start with a transition at the end of the cached opening, or a storyboard whose first transformation starts at zero. The incoming scene's time is its arrival. For example, the forest begins to emerge at 32 seconds, arrives at 44 and has four seconds left to move before the next change. Describe what the camera will **see at arrival** in the prompt. A short, concrete description of the new subject helps distinguish it from the opening.

For new stills, run local ComfyUI with Z-Image Base (`z_image_bf16.safetensors`), the Qwen text encoder (`qwen_3_4b.safetensors`) and `ae.safetensors`. Use the [CPU scene matcher environment](storyboards.md#check-whether-the-destination-arrived) for ranking. A scene with a reference also needs the RFInversion and UntwistingRoPE nodes. Discovery applies the reference once, then lets subsequent steps evolve freely.

Run these commands from the checkout. Replace `journey.json` with your file. The first command generates up to six local stills, feeding each into the next. To try this with the sample instead, copy the sample JSON beside the original and add `"transition_seconds": 8` to the second scene so the transition starts at zero. The starter must match the storyboard resolution. The second opens a local review page. If a browser doesn't open, follow the printed address. Leave that terminal running during review.

```bash
./visualizer discover journey.json --generate
./visualizer review journey.json --browser
```

- Add `--port 8189` if ComfyUI uses a different local port. Set `--candidates` from 3 to 6. Add `--browser` directly to discovery to open the result when ready.
- With ComfyUI on Windows and CLIP in WSL, run `discover journey.json --collect` using Windows Python and the checkout's `visualizer` script. Then run `./visualizer discover journey.json --rank` in WSL on the same files, with the same candidate count. Keep the entire discovery folder together, including the camera projection saved during collection. Ranking uses those exact pixels across platforms. Neither step requires a network service outside your computer.
- With an attached opening, the timeline shows both the time in the complete film and the time in this chapter. Use chapter time for CLI options such as `--through`.
- Use the arrow keys or thumbnails to scrub. Choose a comparison image and drag the divider. Add or remove guides, or set an earlier destination. **Preview order** steps through stills. **Save choices locally** updates the plan. **Restore automatic picks** immediately clears the saved override. Close the server with Ctrl+C.
- Without a browser, run `./visualizer review journey.json`. For example, `./visualizer review journey.json --select 2,4,5` saves 2 and 4 as guides and 5 as the destination. Use increasing candidate numbers. Zero is the fixed source. Run `./visualizer review journey.json --restore` to return to the automatic suggestion.

The matcher checks whether a candidate fits the incoming subject better than the old one and improves on the source. It also considers detail, exposure and how broadly structure fills the picture. Scores compare candidates within this run. If none pass the two subject checks, the tool flags its best suggestion for review. The director adapts guide count and spacing to the shot. A boundary frame is shared between adjacent shots.

Stills, generation records, the automatic proposal and any saved choices stay beside the production record in `NAME.production.discovery/`. Reopening an existing proposal uses no models. Changing the source, cue or images can invalidate a proposal. Preserve the original files and work on a new story copy with a separate production record to try another direction. The `plan` and `render` commands read the saved choices. Discovery and review never start animation or submit paid work.

## Direct a transition

Run `./visualizer review story.json` to read the direction for each pending shot. A morph follows connected shapes through the change. Evolution introduces growth early. Inward and outward journeys reveal different scales. Elaboration keeps the scene established while animating the details you describe. The director uses the story and local measurements without a language model.

New discoveries use the amount of visual change and the transition type to choose a guide count. When there are enough images, the director clusters them near the middle of a long change, with more time on either side. A four-second morph keeps the rhythm of the original wolf study. Guides land on the model’s eight-frame grid. A shot still hands its actual final image to the next one.

Intermediate images usually receive half strength. A larger layout change during a morph can increase that to three quarters. A closely spaced burst of distinct shapes can keep full strength. Manual `--guide` pins and endpoints keep normal influence. These are generation settings. The separate finishing pass adjusts the timing of existing footage.

For more control, add one optional `transformation` sentence to the incoming scene after reviewing the images. Describe how a visible part of the old scene changes into a visible part of the new one.

```json
{
  "seconds": 8,
  "transition_seconds": 8,
  "prompt": "A luminous garden of glass flowers",
  "transformation": "The tips of the crystal spires split along their seams and curl outward into petals."
}
```

Run `./visualizer review story.json` to inspect the resulting directions. Editing this sentence keeps your discovery images and choices. It can change which animation takes you need. Earlier production records keep the previous behavior for unchanged scenes. Adding a transformation sentence to an old cue opts that cue into the new timing and direction.

To compare an alternate motion note while keeping the original story, copy the story beside the original and edit only that sentence. In this example the new file is `alternate.json`. Both versions read the same saved selection, so leave those choices unchanged while comparing.

```bash
./visualizer review alternate.json --production story.production.json
```

Watch the generated shots before easing. Follow one recognizable edge across each join. An object that fades in, pops into place, or freezes while the camera resets needs a closer look even when the frames are individually detailed.

### Visit a promising image along the way

A striking image can still fall short of the intended destination. The director checks progress toward the prompt, detail, composition and similarity to the opening layout. It can suggest a stop when the destination is uncertain. Ignore the suggestion to keep the direct route.

For a transition lasting at least 12 seconds, select a candidate in the browser and choose **Visit current image, then continue**. Save any pending edits first. Alternatively, run the following in your terminal for candidate 3.

```bash
./visualizer review journey.json --stop-at 3
./visualizer plan journey.json
```

The first four seconds reach the candidate using earlier selected guides. The next four let it develop. The remaining time stays reserved for the original destination. Later candidates from the old route are left out because the new motion changes the starting view. The plan marks where a fresh discovery is needed. No cue moves, and no search or animation starts automatically. Use **Restore automatic picks** or `./visualizer review journey.json --restore` to undo the stop.

### Continue from a rendered shot

For a separate chapter, prepare a fresh storyboard with an opening scene, a valid starter and a transition beginning at zero. Point to a local LTX run directory containing `receipt.json` and the original PNGs. Replace the paths below with your own. The first command binds the input without running a model.

```bash
./visualizer discover next.json --from-shot ./previous/run
./visualizer review next.json
```

The verified final frame replaces the storyboard starter for discovery. OpenCV measures movement before the endpoint and, when reliable, projects the view slightly forward **only for the first generated still**. The source frame remains exact. Use `--no-projection` with the first command to keep a static view or change camera direction. Keep the original run available.

When you want new candidates, start local ComfyUI and run `./visualizer discover next.json --generate`.

## Bind and replay a 24.1 production

Use the [private bundle](reference-production.md) and its separately recorded manifest digest. Binding is a one-time, explicit association between the intended story and the approved historical takes. The archive's original generation prompts and exact guides remain authoritative for those takes. Binding validates the source images, archived arrival prompts, shot roles, resolution and timeline. It records the new creative directions as the approved baseline. It cannot infer creative equivalence between arbitrary prompts.

```bash
./visualizer discover opening.json --bind-cache "$bundle" --sha256 "$digest"
./visualizer review opening.json
./visualizer render opening.json --output my-opening
```

The output directory must be new. Rendering checks every archived input and produces `assembly.mp4` and `finished.mp4`. Use the same FFmpeg build and OpenCV for Python as the original production for byte equality. To invoke a matching Windows build from WSL on a mounted Windows drive, pass `--ffmpeg ffmpeg.exe`. The tool checks both output hashes.

Reuse a saved record without copying the media or editing the longer story. The first cues and assets must agree with the approved opening.

```bash
./visualizer plan journey.json --production opening.production.json
./visualizer render journey.json --production opening.production.json --through 32 --output opening-replay
```

You can also bind the longer file directly, saving its own production record. `--through` must end at the complete cached cut. An unqualified render of an unfinished story stops before encoding. Edited inputs invalidate the affected shots, and a failed cache check never falls back to paid generation.
