# Plan and render a hybrid film

Start with one storyboard and [produce a complete film](#produce-a-complete-storyboard). To work one chapter at a time, [preview cost and render a chapter](#render-and-resume-a-chapter) or [replay a saved production](#bind-and-replay-a-241-production). For the [two-minute wolf example](../README.md#try-the-porcelain-passage-reference-storyboard), discover and review on your computer, animate with LTX on Modal and finish locally.

For creative decisions, see [Direct a hybrid film with an artist](authoring/creative-principles.md).

**Current format.** Plan around four-second shots. For LTX production and transformation smoothing, use 1792 x 1008 at 24 fps. Use silent footage for finishing and add audio afterward.

**Continuing an existing project?** Use the same storyboard and working directory. Keep the production JSON, discovery folder and hidden `.visualizer/` folder together. Preview with `./visualizer produce story.json` to check which shots the engine can reuse. For a [v1 bundle](../LEGACY.md), keep using `./visualizer render --bundle` with the bundle directory.

## Choose your setup

Start in Bash at the root of a source checkout. The current `visualizer setup` preferences apply to v1 bundles. Follow the steps here for a hybrid storyboard. [Install the Linux or WSL tools](linux.md#install-once) and activate that environment. Planning works before you install models. Use a short project path outside the checkout for your own board and images. Nested discovery paths can exceed the Windows path limit.

| Goal | What to have ready |
| --- | --- |
| Plan and preview | Python with the Linux requirements. The example below uses the bundled wolf starter. |
| Discover and rank new stills | Local ComfyUI with the [three Z-Image files](hybrid-readiness.md#model-and-software-review), plus CPU CLIP in the ranking environment. Only boards with a reference need the extra conditioning nodes. |
| Animate | Use [Modal LTX](#start-only-the-shots-you-chose) with an existing hybrid workspace. You can skip installing LTX on your own GPU. The v1 workflows provision a different engine. |
| Assemble and finish | FFmpeg and FFprobe. For interpolated edits, use the [RIFE 4.6 executable for your OS](#finish-a-whole-film-automatically). |

For discovery, place each of the three linked files under the indicated ComfyUI `models/` subfolder and restart ComfyUI. Use its default address `127.0.0.1:8188`. The wolf example needs no optional reference nodes. Run these commands once in the activated Python environment that will **rank** images. The second command downloads and verifies the CPU matcher.

```bash
python -m pip install -r requirements-scenes.txt
python -m tools.scene_readiness install
```

With ComfyUI on Windows and ranking in WSL, [collect and rank separately](#find-and-review-the-next-destination) in the same project directory. Use the same storyboard, candidate count and transition start in both commands.

**Automatic or directed?** [Automatic production](#choose-automatic-or-directed-production) proceeds with the engine’s suggestions. Add `--review` to stop before animating each new unreviewed transition. You can accept the route or pick different numbered images. Earlier shots can still run before the pause. For a single storyboard, keep using its production record so the CLI can reuse approved work.

## Try the planner

Run from the checkout with Python 3.11+ and Pillow installed. No models, tokens or cloud services are required.

```bash
./visualizer plan docs/examples/hybrid.json
./visualizer discover docs/examples/hybrid.json
./visualizer review docs/examples/hybrid.json
```

This short sample starts with an elaboration. To try a transformation from the first frame, use [Porcelain Passage](../README.md#try-the-porcelain-passage-reference-storyboard). The sample has no cached production, so pending shots are expected. Use `--json` with any of these commands for the machine-readable plan. To use the existing renderer, keep using `./visualizer render --bundle ...`.

## Write the story

Start with [the editable example](examples/hybrid.json). Keep image paths relative to the story file.

- Set `starter`, `duration` in seconds, `resolution` as width and height, an overall `style`, and `scenes`. A display `name` is optional.
- Each scene has a `prompt` and one arrival time. Start at zero. Specify `seconds` or a one-based `bar` and optional `beat` with a `music` clock. At 120 BPM in 4/4, bar 3 starts at four seconds. Optional clock settings are `beats_per_bar` and `offset_seconds`.
- Use `transition` on incoming scenes. The choices are `morph` (default), `journey_inward`, `journey_outward` and `evolution`. Add `camera`, `reference` and `elaboration` to describe the movement, visual influence and activity once the scene arrives.
- The planner uses 24 fps and four-second shots. Set the arrival and let the director [choose the start](#transition-timing), or specify `transition_seconds`. Off-grid cues and overlapping transitions are rejected.
- Reference images describe an influence. A guide pins a specific frame. The planner lists each shot's dependency, behavior and cue index. Frame ranges include the start and exclude the end.

## Produce a complete storyboard

Use `produce` when you want the engine to work through every scene in order. Keep one editable storyboard in your project folder. The engine waits for the actual end of a shot before looking for the next scene. At a transition it can discover stills, reuse saved choices or follow a pinned destination. Elaboration shots animate the current scene directly.

Run the examples in Bash from the checkout with your [Linux environment](linux.md#install-once) active. Replace `story.json` with the path to your board. Start with this free preview. The default estimate assumes LTX on Modal. Execution always needs an explicit provider and shot limit. It reads local files and shows a conservative estimate for animating the remaining shots on Modal.

```bash
./visualizer produce story.json
```

For execution you need [local discovery and ranking](#find-and-review-the-next-destination) and the [animation provider](#start-only-the-shots-you-chose) you chose. Discovery always runs locally, including when you choose Modal for animation. Run the coordinator where it can reach both ComfyUI and CPU CLIP. For a split setup use the separate collection and ranking commands below.

### Choose automatic or directed production

**Directed.** Add `--review` to pause before animating an unreviewed transition. The command below can spend money on Modal. It may animate earlier shots before the first pause. Use `--local` instead to keep animation local.

```bash
./visualizer produce story.json --modal --review --execute --max-new-shots 3 --output cut
```

At a pause, use one of the two commands printed by the engine. For example, if the transition starts at eight seconds, run `./visualizer review story.json --after 8 --browser`, save your choices and close the server with Ctrl+C. To accept the suggestion directly, run `./visualizer review story.json --after 8 --select auto`. An [intermediate stop](#visit-a-promising-image-along-the-way) adds a fresh search after the stop has had time to develop. The original arrival time stays fixed.

**Automatic.** This example allows up to three new four-second animations on Modal. Each new shot can incur charges. Use a new output directory. The command writes `cut/film.mp4` once the requested duration is complete.

```bash
./visualizer produce story.json --modal --execute --max-new-shots 3 --output cut
```

### Continue or revise

- **Reached the shot limit or saved your picks?** Preview again and repeat the production command with the allowance you want to grant now. Each invocation has its own limit across all scenes. Reuse is free. Each new search uses up to six local stills. Choose three to six with `--candidates`. Use `--through 12` to stop at twelve seconds.
- **Lost a connection during animation?** Run `./visualizer produce story.json --resume`. This retrieves submitted work only. It never starts a search or submits another animation. Then preview before authorizing more work.
- **Changing one scene?** Edit the JSON and preview again. Changing only a `transformation` sentence keeps the proposed images. A changed handoff can affect later shots. Reverting an edit can recover the original choices and takes. Keep the production record, discovery folder and hidden `.visualizer/` folder together.
- **Ready to export?** Run `./visualizer produce story.json --assemble --output another-cut` for an offline assembly of verified takes. To rebuild an older revision, use its saved cut with `render --assemble` as described below. [Whole-film finishing](#finish-a-whole-film-automatically) is a separate step.

## Save a choice

For an existing story in your own workspace, pin an image at an absolute frame using a multiple of eight. For example, frame 72 is three seconds into the film.

```bash
./visualizer discover story.json --guide 72=guides/arrival.png
./visualizer review story.json
```

Repeat `--guide` for additional choices in the same command. The CLI creates `story.production.json` beside the story. It never replaces an existing record. Use `--production alternate.json` on each command for a separate selection. Frame choices on a shot boundary apply to both neighboring shots. No paid work starts when you save. A guide that differs from the archived input requires a new shot. The current planner conservatively marks downstream dependencies pending.

## Find and review the next destination

Start with a transition at the end of the cached opening, or a storyboard whose first transformation starts at zero. The incoming scene's time is its arrival. In *Porcelain Passage*, crystal branches grow from the riverbanks at 32 seconds, the new landscape arrives at 40, and the camera drifts for four seconds before the forest transition. Describe what the camera will **see at arrival** in the prompt. A short, concrete description of the new subject helps distinguish it from the opening.

For new stills, run local ComfyUI with Z-Image Base (`z_image_bf16.safetensors`), the Qwen text encoder (`qwen_3_4b.safetensors`) and `ae.safetensors`. Use the [CPU scene matcher](#choose-your-setup) for ranking. A scene with a reference also needs the RFInversion and UntwistingRoPE nodes. Discovery applies the reference once, then lets subsequent steps evolve freely.

Run these commands from the checkout. Replace `journey.json` with your file. The first command generates up to six local stills, feeding each into the next. Use a copy of [Porcelain Passage](../README.md#try-the-porcelain-passage-reference-storyboard) for a transition starting at zero. The starter must match the storyboard resolution. The second opens a local review page. If a browser doesn't open, follow the printed address. Leave that terminal running during review.

```bash
./visualizer discover journey.json --generate
./visualizer review journey.json --browser
```

- Add `--port 8189` if ComfyUI uses a different local port. Set `--candidates` from 3 to 6. Add `--browser` directly to discovery to open the result when ready.
- With ComfyUI on Windows and CLIP in WSL, run `discover journey.json --collect` using Windows Python and the checkout's `visualizer` script. Then run `./visualizer discover journey.json --rank` in WSL on the same files, with the same candidate count. Keep the entire discovery folder together, including the camera projection saved during collection. For later scenes, stop production with `--through` at the transition start. Add `--after` with that same time to both collection and ranking before continuing production. Ranking uses those exact pixels across platforms. Neither step requires a network service outside your computer.
- With an attached opening, the timeline shows both the time in the complete film and the time in this chapter. Use chapter time for CLI options such as `--through`.
- Use the arrow keys or thumbnails to scrub. Choose a comparison image and drag the divider. Add or remove guides, or set an earlier destination. **Preview order** steps through stills. **Save choices locally** updates the plan. **Restore automatic picks** clears the saved override. To approve those picks for directed production, save them again. Close the server with Ctrl+C.
- Without a browser, run `./visualizer review journey.json`. For example, `./visualizer review journey.json --select 2,4,5` saves 2 and 4 as guides and 5 as the destination. Use increasing candidate numbers. Zero is the fixed source. Run `./visualizer review journey.json --restore` to return to the automatic suggestion.

The matcher checks whether a candidate fits the incoming subject better than the old one and improves on the source. It also considers detail, exposure and how broadly structure fills the picture. Scores compare candidates within this run. If none pass the two subject checks, the tool flags its best suggestion for review. The director adapts guide count and spacing to the shot. A boundary frame is shared between adjacent shots.

Stills, generation records, the automatic proposal and any saved choices stay beside the production record in `NAME.production.discovery/`. Reopening an existing proposal uses no models. Changing the source, cue or images can invalidate a proposal. The coordinator keeps earlier proposals when you edit a scene. To compare two independent sets of choices for identical prompts, use a separate production record. The `plan` and `render` commands read the saved choices. Discovery and review never start animation or submit paid work. Even with `produce --modal`, missing Z-Image stills are generated in local ComfyUI and ranked locally. Only the LTX shots run on Modal. See the [cloud discovery proposal](hybrid-engine.md#proposed-modal-discovery) for a possible future workflow without a local GPU.

## Transition timing

In a new production, omit `transition_seconds` to work backward from a fixed arrival. The director uses up to **12 seconds for evolution** and **16 seconds for a morph or a journey**. When the preceding scene has an `elaboration`, it gets at least one four-second shot if the gap allows. Shorter gaps shorten the transition. The director keeps the film duration and every arrival in seconds or musical bars.

For example, suppose a scene arrives at 20 seconds and a journey ends at 36. The journey starts at 20 if the first scene has no elaboration, or 24 if it has one. Set `"transition_seconds": 8` to start at 28 instead. An explicit duration takes priority and must fit between arrivals. Use `./visualizer plan STORY.json` to see what will happen before generating stills.

On transitions of three shots or more, automatic selection gives each chosen still a shot boundary. A four-shot journey can therefore reach four distinct images without asking the model to hit a fifth between them. Short transitions retain their faster rhythm. Artists can still add guides between shot boundaries in review.

Saved production records from versions 1 and 2 keep their four-second default and earlier guide selection. Existing explicit timings stay in force. To try the new pacing independently, save a copy of the story under a new name and omit the durations you want the engine to choose.

## Direct a transition

Run `./visualizer review story.json` to read the direction for each pending shot. A morph follows connected shapes through the change. Evolution introduces growth early. Inward and outward journeys reveal different scales. Elaboration keeps the scene established while animating the details you describe. The director uses the story and local measurements without a language model.

On short transitions the director uses visual change and transition type to choose a guide count. On longer ones it budgets one automatic guide per shot, including the destination. When more guides than shots are selected, the director clusters guides toward the middle of the change. A four-second morph keeps the rhythm of the original wolf study. Guides land on the model’s eight-frame grid. A shot still hands its actual final image to the next one.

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

Run `./visualizer review story.json` to inspect the resulting directions and `./visualizer render story.json --modal` for a free preview. Editing this sentence keeps your discovery images and choices. It can change which animation takes you need. Earlier production records keep the previous behavior for unchanged scenes. Adding a transformation sentence to an old cue opts that cue into the new timing and direction.

To compare an alternate motion note while keeping the original story, copy the story beside the original and edit only that sentence. In this example the new file is `alternate.json`. Both versions read the same saved selection, so leave those choices unchanged while comparing.

```bash
./visualizer review alternate.json --production story.production.json
./visualizer render alternate.json --production story.production.json --modal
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

When you want new candidates, start local ComfyUI and run `./visualizer discover next.json --generate`. To include the approved silent film in the next export, add `--prefix ./approved.mp4` to the initial `--from-shot` command. Use its matching final shot directory. The CLI checks the film’s format, timing and hash. You choose the matching take.

## Render and resume a chapter

Run these commands in a Linux or WSL terminal from the checkout with your Python environment active. Replace `story.json` with your storyboard. This experimental path uses four-second shots at 1792 × 1008 and 24 fps. Review the choices first. Keep the production record, discovery folder and hidden `.visualizer/` directory together on a disk with space for the PNG frames.

### Preview without spending

```bash
./visualizer render story.json --modal --through 8
```

Use `--local` for a local preview. Neither preview contacts a provider. Times in `--through`, `--after` and `--vary` are storyboard seconds. When you attach an earlier film with `--prefix`, the printed timeline includes its duration.

| Preview | Meaning |
| --- | --- |
| reuse | The verified take is available locally. |
| new | The shot needs generation. |
| dependent | The previous shot must finish before the CLI knows if this one can be reused. The estimate includes it. |
| blocked | A decision or discovery is missing. Resolve it or shorten the request with `--through`. |
| submitting or running | Reconnect with `--resume`. |

Modal estimates use 135 seconds per shot as a planning assumption. The CLI also estimates compute at the 900-second sandbox cutoff per shot. Storage and transfer cost extra. These estimates are separate from your account spending limits.

### Start only the shots you chose

For the recommended Modal path you need a workspace already provisioned for hybrid animation. If you only have a v1 deployment, you can review stills locally or use the advanced local option below. [Provisioning support is in development](https://github.com/bmantoni/thematic-evolution-ai-video-generator/issues/157).

In the activated Linux environment, install the client once. Sign in when needed, then set the image ID for this terminal. Replace the value with the ID from your tested hybrid image.

```bash
python -m pip install modal==1.7.0
modal token new --expires-in 12h
export VISUALIZER_LTX_IMAGE="im-YOUR-IMAGE-ID"
```

For **paid Modal generation**, the workspace needs the `visualizer-custom` app, verified LTX model volume and tested ComfyUI image. The default environment is `visualizer-dev`. Use `MODAL_ENVIRONMENT` to select another provisioned environment. This command uploads the needed images and workflow privately and runs at most two sequential L40S jobs.

```bash
./visualizer render story.json --modal --through 8 --execute --max-new-shots 2
```

For **optional local LTX animation**, run ComfyUI on this host with the [three LTX weights](../tools/ltx/models.json) in the corresponding model directories. The research workflows use ComfyUI 0.46.0. Run the following after previewing locally. Use `--port` if the server uses a port other than 8188.

```bash
./visualizer render story.json --local --through 8 --execute --max-new-shots 2
```

If the maximum possible new work exceeds your allowance, the command stops before submitting anything. Each take saves its inputs, job record and verified frames locally. The previous shot’s last frame starts the next one. When a transition begins at eight seconds, you can generate and review the next set of stills from that exact point.

```bash
./visualizer discover story.json --after 8 --generate
./visualizer review story.json --after 8 --browser
./visualizer render story.json --modal --through 12
```

### Recover after a disconnect

```bash
./visualizer render story.json --resume --through 8
./visualizer render story.json --modal --through 8
```

Resume only collects existing work. It uses the saved provider and job ID, or the unique Modal name if the connection dropped during submission. If local submission was never confirmed, inspect ComfyUI history. An unresolved or failed take stops production. Check provider status before deliberately starting another take. Keep the same `--production` and `--vary` options when reconnecting.

Modal keeps the job's input images, workflow and frame archive in a private `ltx-shot-…` volume for recovery. Its name is in the take's `job.json`. After checking your local copy, you can remove that specific volume in the Modal dashboard to stop storage charges. Keep the shared model volume.

### Assemble or compare a different take

With FFmpeg and FFprobe on your path, assemble verified shots into a **new** folder. Open `cut-a/film.mp4`. The adjacent `cut.json` records the selected takes. You can [finish the assembled film](#finish-a-whole-film-automatically) separately.

```bash
./visualizer render story.json --assemble --through 8 --output cut-a
./visualizer render story.json --modal --through 8 --vary 4=27
```

The second command previews another seed for seconds 4–8 with the same destination guide. To produce just that variation after checking the estimate, run the following paid command.

```bash
./visualizer render story.json --modal --through 8 --vary 4=27 --execute --max-new-shots 1 --output cut-b
```

Each completed shot also saves a snapshot. Copy the path printed after `Saved cut` and use it in place of the storyboard, for example `./visualizer render .visualizer/cut-HASH.json --assemble --output restored`. This rebuilds that revision using the saved takes and any attached opening even if you edited your story or changed your picks. Keep the original files in place.

Continue using `--vary 4=27` to follow that take. Omit it to return to the original. Later shots can be reused when their actual input images, workflow and model settings match. A shared destination guide alone cannot guarantee the same final frame.

## Finish a whole film automatically

Start with the silent `film.mp4` from [production](#produce-a-complete-storyboard). Use this pass once on the assembled film, before adding sound. It expects 1792 × 1008, 24 fps and complete four-second shots. Keep the matching `cut.json` beside the movie so the engine can preserve the chosen guide times.

Run this in Bash from the checkout with your Linux environment active. Replace the paths with your film and the storyboard that matches its full duration. This first command measures the film and prints a proposed edit. It writes a plan only.

```bash
./visualizer finish cut/film.mp4 --auto --story story.json --output preview
```

Read the suggested times in the terminal. If they look right, supply your local RIFE executable and choose a fresh output folder. This example also asks the engine to smooth the return to the opening. **Omit `--loop` for a film that ends normally.** Use the same flag in the preview to inspect the proposed loop adjustment.

```bash
./visualizer finish cut/film.mp4 --auto --story story.json --loop \
  --rife /path/to/rife-ncnn-vulkan --output final
```

Open `final/finished.mp4`. Play through the joins, including the end back into the opening. The original stays intact. Processing runs locally with OpenCV, FFmpeg, FFprobe and RIFE 4.6. Use RIFE for the same operating system as Python and keep its `rife-v4.6` model folder beside the executable. Leave space for temporary PNGs during interpolation.

| What the engine sees | What it does |
| --- | --- |
| A sudden change in speed | Eases the speed on both sides of a cue while keeping the arrival on its scheduled frame or bar. |
| A forward push stalls and then resumes | Adds a small centered zoom and lets real forward travel absorb the return to normal framing. It can also ease into a closer view already present at the next join. |
| Repeated weak steps followed by abrupt transformations | Smooths those steps between fixed images. That section gets one timing adjustment, even when the camera is also moving. |
| A quiet ending close to the opening, with a visible jump on repeat | With `--loop`, eases the final seven frames toward the actual first frame. A large visual mismatch is left for review. |
| Stable motion or no clear correction | Keeps the existing movement. |

Use `--protect 12 16` to leave an intentional stop or cut alone, or `--pin 46` to keep a specific moment fixed. Repeat either option as needed. Add `--no-glide` to keep the original framing or `--no-continuity` to disable transformation repairs. Without `--story`, the engine has no scene directions and skips forward glides. Plain exports without a matching cut have no saved guide times. Pin important frames yourself.

The plan and result files give the mean change in grayscale levels at each join and across the loop. Smaller numbers mean less visible change, which may or may not suit the scene. Check the video before accepting a correction. The separate tools below remain available for individual passes.

## Finish camera motion locally

Use `./visualizer finish` on an assembled **silent, constant-frame-rate video** before adding audio. You need the local Python environment with NumPy and OpenCV, plus FFmpeg and FFprobe on your path. Run the commands below from the checkout in a terminal. Replace the sample paths with your own.

First inspect the suggested changes. This example protects the first 40 seconds of a longer film.

```bash
./visualizer finish film.mp4 --protect 0 40 --output timing-preview
```

The terminal lists each proposed interval and the speed changes that triggered it. Open `timing-preview/plan.json` to inspect the measurements, four-second joins and mapping from output frames to source frames. No interpolation or cloud calls take place.

To make a new video, supply the local RIFE executable with its sibling `rife-v4.6` folder and a **new** output directory.

```bash
./visualizer finish film.mp4 --protect 0 40 --output timing-final \
  --rife /path/to/rife-ncnn-vulkan
```

Watch `timing-final/finished.mp4`. The command checks the duration, frame count and timestamps. It records the measured result in `result.json`. The source stays untouched. Protected timing survives re-encoding, which can change individual pixels. If nothing needs easing the film is copied.

Choose any of these controls for **both** commands.

- `--protect 12 16` keeps an entire interval on its original timing. Use it for an intentional pause, sudden move or cut. Repeat for multiple intervals.
- `--pin 46` keeps a particular image at the same second. Adjacent intervals may still change speed.
- `--story journey.json` pins all scene arrivals from a matching hybrid storyboard, including bars and beats. The duration must match and cues must fall on whole frames. Use this only if the board reflects the current edit.

The finisher compares visible movement around each frame. It groups nearby speed changes, leaves likely cuts and sustained rests alone, and estimates brief gaps in tracking from neighboring frames. Subject movement can influence the estimate. Check for unintended changes around reveals and protect any creative timing you want to keep. This pass adjusts existing footage. Generating new motion between shots remains separate work.

### Smooth transformations

Use `--continuity` when a changing object seems to hold for a frame and then jump ahead. For a sudden change in camera speed, use the timing pass above. If you use a forward glide, run it first. The continuity pass keeps that camera path.

Use a silent 24 fps hybrid film at 1792 × 1008 with complete four-second shots. Run these commands from the checkout, using your film and your RIFE executable. The first command lists the affected shots without generating frames. The second saves a new movie.

```bash
./visualizer finish moving/finished.mp4 --continuity --output inspect-changes
./visualizer finish moving/finished.mp4 --continuity --rife /path/to/rife-ncnn-vulkan --output smooth
```

Watch `smooth/finished.mp4` alongside your original. The engine looks for repeated alternating small and large changes. It rebuilds uneven steps with local RIFE and spreads sudden bursts of change over nearby frames between fixed guides. Shot boundaries, duration and guide times stay fixed. Sections sharing a video keyframe with a repair may be re-encoded. Check fine edges for softening or doubling. This pass cannot turn a dissolve into physical growth.

- Keep the original cut folders, production store and attached openings together. The finisher follows the saved chapters, uses verified source frames and reapplies each saved glide. For a matching glided film, use `smooth/handoff` and `smooth/finished.mp4` together when starting the next scene.
- A standalone movie has no guide metadata. The engine uses the displayed frames and locks shot boundaries. Add `--pin 12.5` for a precise cue, `--protect 8 12` for intentional stepped motion, or `--story journey.json` to lock arrivals from a matching full-length storyboard. Use the same options for preview and render.
- Each new output folder contains `plan.json`. For each shot it records whether raw frames were available, the fixed frames, detected weak steps and local source frames used for interpolation. If no shots need work the film is copied unchanged. No cloud jobs are submitted.

### Carry a forward glide into the next scene

If the camera is moving forward before a transformation and stalls as the scenery changes, try `--glide`. Use it once on the **whole new chapter** so the push continues across its shot boundaries. Skip it for a deliberate stop, pullback or change of direction.

From the checkout, run the following commands with your storyboard paths. The first assembles already rendered shots for a chapter that started with `--prefix`. Keep the output folder beside the storyboard's production record and `.visualizer/`. If you already have that cut, start at the second command.

```bash
./visualizer render chapter.json --assemble --output cut
./visualizer finish cut/film.mp4 --glide --output moving
```

Watch `moving/finished.mp4`. The previous film stays intact. The engine measures how quickly the view was advancing as the new chapter began. It allows a gradual slowdown and fills gaps with a centered zoom, capped at 1.18× across the chapter. Existing forward motion reduces the correction. No frames change time. Check the edges of the picture for lost detail. A zoom cannot see around objects or reveal new scenery.

To continue, set the next storyboard’s starter to `moving/handoff/frame_096.png` relative to that storyboard. Run this once with a fresh production record.

```bash
./visualizer discover next.json --from-shot moving/handoff --prefix moving/finished.mp4
```

The handoff uses the real next frame with the same framing as the finished chapter. Keeping the film and handoff together prevents a visible jump back to the wider view. Continue with [local keyframe discovery](#find-and-review-the-next-destination). These commands make no provider requests.

This mode needs a verified hybrid cut, its original opening and the last take. It checks the approach and declines sustained backward travel or unreliable tracking. For one weak measurement between two confidently tracked, nearly still views, it estimates the camera speed from those neighbors. The source frames stay on their original timing. If a fast object briefly blocks the view, the glide holds its current crop for up to one second when clear forward travel brackets the gap. Use the original cut in those cases. Keep timing edits such as `--rife` separate, ideally on the final assembled film.

### Preview a forward glide

If the camera stops while the scene is changing, try a local comparison. Use a short, silent excerpt of one continuous forward move. Include at least half a second of clear forward movement before the transition. End the excerpt where you want to judge the new framing.

From the checkout, run this example for a transition starting four seconds into the excerpt.

```bash
python -m tools.glide_study approach.mp4 --start 4 --output glide-preview
```

Compare `glide-preview/glide.mp4` with the input. The preview gradually slows the incoming push and uses a centered crop to fill gaps in forward movement. Every image stays on the same beat. The zoom can reach 1.18×, so check the edges. This study cannot reveal a new perspective. Avoid using it across cuts, pullbacks or intentional pauses. The framing can jump if you append an uncropped shot. The regular finish command is unchanged.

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
