# Study source frames offline

Use this developer tool to find a moment worth holding, then check what changed just before and after it. It reads the source PNGs saved before RIFE, encoding and post effects. It runs on CPU with the project's Python dependencies. No Modal sign-in is needed.

For an offline shortlist and proposed guide timing, see [Preview a transition from saved images](keyframe-planning.md).

## Choose a branch point

Open Bash in the project folder with the [Linux environment](linux.md#install-once) active. Run `./visualizer jobs` to find the ID or path of a finished job. Use the original source PNGs from before interpolation. An exported MP4 alone cannot reconstruct the original frames.

**Pick a frame visually.** Choose one command below. Replace the job ID and paths with yours. Give the viewer a new folder outside the job and bundle. Keeping it beside your render makes the relative image links easy to use under WSL.

For a local render, the job already has a copy of its inputs.

```bash
./visualizer branch abc123def456 --view "$HOME/frame-picker"
```

For a Modal render, [download the job](../LEGACY.md#reconnect-after-closing-the-terminal) first. Point `--bundle` to the original folder with the unchanged `board.json`, starter and references. If you rendered without a manifest the CLI reconstructs one in memory.

```bash
./visualizer branch abc123def456 --bundle "$HOME/wolf" --view "$HOME/frame-picker"
```

To start the viewer at a particular cut, include `--after-frame 39` alongside `--view`. Open the printed `index.html` in your browser. Drag the slider or chart, or step one source frame at a time with the arrow keys. The left image is the **last frame you keep**. The right image is the **first frame you would replace** in the original video. The peaks are suggestions for finding detail. Choose the composition you like.

**Check the cut.** Click **Copy preview command** and paste it in Bash from the project folder. You can also skip the viewer if you already know the frame number. For example, to preview a local ending for a downloaded Modal job, run the following command.

```bash
./visualizer branch abc123def456 --bundle "$HOME/wolf" --after-frame 39 --seed 204039 --local --check
```

In a 16-second video generated at 4 FPS, frame 39 appears at 9.75 seconds. You keep frames 0–39. Frame 40 starts the new ending at 10 seconds. That leaves 24 source frames to replace. The complete take would still play for 384 frames at 24 FPS.

- Omit `--seed` to preview keeping the same seeds. A different GPU can still change the result.
- Replace `--local` with `--modal` for a rough L40S estimate including startup and the remaining sampling steps. Camera-only frames do not use FLUX. Storage, transfer and replay overhead can affect the final cost.
- The preview checks the whole source sequence against the saved frame hashes and dimensions. If a file is missing, restore the original job or complete the download. Use [resume](../LEGACY.md#resume-an-interrupted-render) for unfinished work.
- The viewer stores paths and links to the original PNGs. Keep the viewer private and leave the files in place.

The viewer and `--check` are offline previews. They never submit work, upload files or create a new take.

## Revise the next scene

Use the preview command from the picker. Add any of these options to direct the **first scene that starts after the selected frame**. The CLI keeps the other prompts and prints any transition or elaboration prompt carried over to a new destination.

| Option | What to describe |
| --- | --- |
| `--transition-prompt` | How the current image becomes the next one |
| `--scene` | The destination and its composition |
| `--elaboration-prompt` | What should keep moving once that scene settles |

For a local job, try this in Bash from the project folder. Replace the ID with yours. For a downloaded job, add the original `--bundle` argument.

```bash
./visualizer branch abc123def456 --after-frame 39 --local --check \
  --transition-prompt "The spiral unwinds into silver roots." \
  --scene "A moonlit forest opens around a winding river." \
  --elaboration-prompt "Keep the river in view as mist moves between the trees."
```

### Change settings or several cues

Use `--storyboard` instead of the prompt options. Copy the complete `board.json` **outside** the input bundle and job folder. Use the job's `inputs/board.json` for a local take, or the original bundle's `board.json` for a downloaded take.

1. Edit future timeline entries in the copy. For example, change a manual `prompt`, adjust `zoom`, or tune `denoise` and `feedback_blend`.
2. Keep the cue times, order, effects, reference files and top-level settings as they are. Leave seeds in the file alone. Add `--seed` to the command if you want a new sequence.
3. Save the copy as `$HOME/ending.json`. Check the revised plan with the same job ID and cut.

```bash
./visualizer branch abc123def456 --after-frame 39 --local --check \
  --storyboard "$HOME/ending.json"
```

The preview lists the changed fields and source frames. If the previous scene eases into a new setting, the change can start before the cue. For example, a denoise change at frame 40 may affect frame 38. In that case, use `--after-frame 37` to include the easing, or keep the original denoise to preserve the later cut.

When ready, replace `--check` with `--render`. The new job saves the revised storyboard, timing, effects and assets. You can keep editing your working copy independently.

## Render the new ending locally

Start [ComfyUI](../LEGACY.md#running-locally) and check your [RIFE setup](linux.md#finish-video-on-the-gpu) if the storyboard uses interpolation. For a Modal scene render that used CPU CLIP, [install the same scene model locally](storyboards.md#check-whether-the-destination-arrived).

Once you like the cut, keep the same job and bundle arguments as your preview. Use `--local --render` to generate the new ending immediately. For a downloaded Modal job, run this in Bash with your job ID and original bundle folder.

```bash
./visualizer branch abc123def456 --bundle "$HOME/wolf" \
  --after-frame 39 --seed 204039 --local --render
```

For a local job, omit `--bundle "$HOME/wolf"`. On Windows, run the command printed by the picker in PowerShell from the project folder. Replace `--check` with `--render` and add `--seed 204039` if you want a different ending.

- **Choose a variation.** A seed gives the whole ending a new, repeatable sequence. It starts at the first replaced frame and uses the original frame numbers. Omit the option to keep all the parent seeds, even when branching an earlier variation. A seed by itself leaves the storyboard, scene cues, frame rate and effects unchanged.
- **Find your video.** The CLI prints the new ID and folder. Use `./visualizer jobs` to find them again. Open `finished.mp4`, or `modulated.mp4` when there are post effects. Use `--output` to choose a new folder yourself.
- **Recover a stopped take.** Restart ComfyUI and run `./visualizer resume NEW_JOB_ID` with the new take's ID and the same checkout. Pass the same `--rife` path if you supplied one. The new job has its own inputs, kept frames and checkpoints. Once generation has started it can resume without the parent folder.

The kept source PNGs are copied byte for byte. The engine replays them to recover scene anchors and feedback. Interpolation and encoding run across the whole take so motion can cross the cut. The last few interpolated images before the first new source frame can change.

## Build a report

From the repository root in Linux or WSL, activate your project environment. Replace each path below with your own. Use the original checked bundle with `manifest.json` and `board.json` and the matching downloaded output with `request.json`, `report.json` and all the `frame_*.png` files. Legacy folders without those records are outside this first version.

```bash
root="$HOME/Videos/Visualizer"
python -m tools.frame_analysis \
  --run "Crystal valley" "$root/wolf-20s-crystals" "$root/wolf-20s-crystals-output" \
  --run "Fractal hold" "$root/wolf-20s" "$root/wolf-20s-output" \
  --picks "Crystal valley" 0,40,50 \
  --report "$root/wolf-study"
```

Use a new report directory outside the bundles and outputs. One `--run` is enough. Add more for comparisons. Picks are optional, zero-based source frame indices. Open the resulting `index.html` in a browser. The HTML links to the PNGs by relative path. Keep the folder layout together and private. Each run also has a CSV in command-line order.

## Explore

- Choose the primary run on the left. The right selector offers runs of the same size, source frame rate and frame count. Confirm the creative inputs are comparable. The header checks exact PNG hashes, so even a metadata change can count as a difference.
- Drag across the chart, move the slider or step with arrow keys. Click an image to inspect its original pixels. Shading marks Redux on the left. Select a measurement to switch plots.
- Jump to a pick, pin it on the right and step forward. The pinned line holds the selected measurement constant. The frame itself stays still, so consider zoom when comparing details. Unpin to return to synchronized runs.
- **Mark frame** records a preferred frame in run A. Add a note about why it matters, or enter a phase name where a new creative intention starts. A phase lasts until the next boundary. Use the buttons above the fields to jump between phases. Clear the field at a boundary to remove it. These labels describe intent and do not change the storyboard.
- **Export A annotations** downloads the current picks, phase boundaries and notes for that run. Export each edited run before closing or reloading. Rebuild with `--annotations "Crystal valley" /path/to/downloaded.json` in place of `--picks` to restore the edits. The render ID must match. Additional command-line picks are merged. The chart and CSV reflect imported annotations. Browser edits require export and a rebuild to update the CSV.

## Interpret the measurements

The tool checks the board against the saved manifest and checks the manifest and PNGs against their receipts. Cues come from a dry run of the current checkout. Use the matching engine revision if timing or planning has changed. Replaying the plan does not reproduce raw diffusion output.

All measurements use the central 80% of width and height and 8-bit grayscale levels. Fine detail is the mean absolute difference from a Gaussian blur at sigma 1 pixel. Medium detail compares blurs at sigma 1 and 4. Edge density is the percentage of pixels marked by Canny at thresholds 50 and 100. Local contrast and entropy average the standard deviation and 32-bin Shannon entropy of complete 32-pixel square tiles, using smaller tiles for very small images.

Frame change measures mean absolute difference after applying the planned camera transform to the preceding frame with OpenCV bicubic resampling. Detail consistency is cosine similarity between the two fine-detail signals after alignment. It is undefined on flat images. Neither measure corrects for independent object motion. The first frame has no predecessor.

A suggested peak is a local maximum of the geometric mean of fine and medium detail more than 5% above its neighborhood median. The window extends about half a second each way, clipped at boundaries. Nearby ties keep the earlier peak. This offline rule looks ahead, does not use your picks and does not trigger stabilization. It can reward noise or miss a good composition. Compare like resolutions. A change in framing alone can move a feature between bands.

These PNGs only show the final feedback result. Separating generation, blending and correction is the purpose of 19.2.

## Compare scene detection at two scales

Use this offline check for a completed automatic scene render. It compares the original measurements at full size with measurements on a grayscale copy capped at 1024 pixels on its longest edge. Both passes read the same verified source PNGs and use the same transition timing, motion and destination checks. For a take that used CPU CLIP, use an environment with the [scene model installed](storyboards.md#check-whether-the-destination-arrived).

From the checkout, activate your Python environment and replace the example paths with yours. For a downloaded Modal take, run this in Bash with the original input folder.

```bash
python -m tools.scene_replay "$HOME/Videos/render/take" --bundle "$HOME/Videos/render/bundle"
```

For a local take with its inputs saved in the job folder, run `python -m tools.scene_replay "$HOME/Videos/local-take"`. Windows uses the same local bundle checker as the branch command.

Read each line as the cue's source frame followed by the first qualifying frame for each measurement scale. For example, `Cue 36  native none  normalized 45` means the normalized detector would stabilize on frame 45. The tool never changes a source frame, starts generation or uploads a bundle. After the first different choice, later scenes still use the original history. A new render is needed to see how that choice affects later images.

## Find a frame to hold

Use this offline study to test when the renderer could give a new scene time to register. Choose the start and length of each transition window **in seconds** from the storyboard. The example opens two four-second windows, one at 8 seconds and another at 12 seconds. The optional annotations file is an export from the viewer above. Omit its entire line to try an unmarked render.

```bash
root="$HOME/Videos/Visualizer"
python -m tools.stabilization \
  --run "Crystal Valley" "$root/wolf-20s-crystals" "$root/wolf-20s-crystals-output" \
  --run "Fractal Hold" "$root/wolf-20s" "$root/wolf-20s-output" \
  --annotations "Crystal Valley" "$root/crystal-valley-notes.json" \
  --search 8 4 --search 12 4 --hold-seconds 2 \
  --report "$root/crystal-valley-candidates"
```

One run is enough. Use the same windows across runs with comparable cue timing. Start after frame zero so each search has a previous scene. Keep the windows in order, inside the render and clear of one another and any authored hold, including its anchor. End each window before any cue that must remain free to transform. The tool cannot infer creative intent from a prompt.

Open `index.html` from the new report directory. Select a window and use the arrows to compare the pinned choice with neighboring frames. The right image initially shows a different artist pick if present, otherwise about a second later. The chart explains why each frame passed or waited. Try **Drop from peak change** to see what triggered the decision. Switch renders to check a control. The CSV records the measurements and first failed check on each frame.

### Decision rule

The selector follows the verified frames in order. It chooses the first frame to pass all checks, once per window. It can pass on the whole window. Later frames still appear for comparison. The tool reads artist picks and notes only after it has made every decision.

- **Is there a new layout?** Apply the camera moves in sequence to the frame just before the window. Compare that view with the current frame using blurred 64 × 36 center crops. Layout difference is one minus their correlation, clipped to 0–1. Require at least 0.20.
- **Is there still texture?** Track the geometric mean of fine and medium detail relative to the best so far in this window. Reject weak medium detail below 1 gray level or fine detail above twice the medium value. Require at least 0.08 detail consistency with the aligned previous frame. These checks can miss structured artifacts.
- **Has the change slowed?** Wait for camera-adjusted frame change to fall at least 20% from its running maximum. The report also tries 15% and 25% independently to show how sensitive the choice is.
- **Is there enough evidence overall?** Require 70 of 100 points. Texture retention contributes up to 45, layout difference up to 35 at 0.50 and consistency up to 20 at 0.40. A higher late score can reflect an increasingly static image. The score measures readiness to hold and says little about aesthetic quality.

The two-second estimate includes the generated anchor, ends at the window boundary if earlier and counts only the following source frames as potential skipped calls. No hold is applied. The next search sees the original preceding frame. A real hold could change the input and the outcome of that next transition. Keep the HTML, CSVs, annotations and source images private.

## Compare smoother holds

Use the developer study after a local [adaptive hold render](storyboards.md#let-the-renderer-choose-when-to-hold) and RIFE interpolation. It works offline on the existing frames. No ComfyUI, model calls or new storyboard settings are needed.

From the checkout with your project environment active, replace the first path with the completed render directory and the second with a **new** directory outside it. The render needs the local checkpoint, plan, source PNGs, `adaptive-holds.json` and the matching `interpolated_24fps` directory (or equivalent for your output rate). Use an integer number of playback ticks per source frame, at least two. The tool checks the plan and checkpoint and verifies every source image at the expected tick in the interpolation.

```bash
python -m tools.hold_easing "$HOME/Videos/Visualizer/crystal-valley-adaptive/adaptive" \
  --report "$HOME/Videos/Visualizer/crystal-valley-easing"
```

Open `index.html` from the report. The original is on the left. Click a transition to loop it. Toggle the two options at the top to change the right side. Use **Play sequence** to watch the changes in context, beginning two seconds before the first anchor. The comparisons have no audio. Watch once at full speed, then try half speed and the frame arrows.

- **Keep every source frame** eases the shape changes in the last interval leading to an anchor and the first interval leading out. Every source image keeps its original place.
- **Wider ramp** usually spreads each change over two source intervals. It lets the next transformation start during the last camera-only interval. At four source FPS this borrows a quarter-second. The anchor and the first generated frame after each hold remain on time. Use the first option when a change should have no extra lead-in.

The study samples neighboring RIFE images at fractional times, corrects them toward the planned camera pose and blends them. The camera follows a linear interpolation of the planned transforms between source ticks. The method can soften fast-changing texture or double an edge. It uses future images during finishing. It cannot change what FLUX generated, introduce new elaboration or save additional generation calls.

The chart tracks changes in brightness after correcting for camera movement. The comparison number measures the largest step between consecutive change values from two source intervals before the marked frame through one playback tick after it. Smaller values indicate a more gradual change by this measure. Judge composition and timing in the video. `motion.csv` contains the playback measurements and resampled times. `metrics.json` also records the jump right at the boundary for each method. Measurements use unencoded frames.

## Capture the feedback stages

For a new **local** diagnostic run, start ComfyUI with the required FLUX models. Run this from the checkout with the project dependencies active. It uses local GPU inference for each generation outside a camera-only hold and saves additional measurements only at the listed indices. Choose two new sibling directories outside the input bundle. Existing Modal jobs, their archives and an ordinary Modal render do not provide these captures.

```bash
root="$HOME/Videos/Visualizer"
python -m tools.feedback_probe \
  --storyboard "$root/crystal-valley-frame-50/board.json" \
  --output "$root/valley-local" \
  --capture "$root/valley-diagnostics" \
  --frames 0 1 7 8 12 20
```

The sample assumes the fresh storyboard and its local starter are already in that folder. On WSL, use the actual mounted folder if they are on your Windows drive. Source frame 0 here is the first new prediction from the starter. The original frame 50 is the starter itself. There is no automatic hold or checkpoint continuation. The tool skips RIFE.

Open each selected frame directory alongside its `metrics.csv` and `settings.json`. Check the source in `capture.json` before interpreting measurements. Simulated captures test the plumbing only.

| File | What to compare |
| --- | --- |
| `camera.png` | Previous output after the camera move, before pre-FLUX effects |
| `upload.png` and `raw.png` | Actual sampling canvas and decoded ComfyUI return, including padding if used |
| `generated.png` | Generated pixels at visible frame dimensions, after removing any padding |
| `blend.png` | Blend of camera and generated pixels before correction, using the recorded algorithm |
| `chroma.png` | Float path only, after chroma processing and rounding, before luminance correction |
| `corrected.png` | Final feedback frame sent to the checkpoint |
| `reference.png` | Active color and luminance reference, separate from Redux conditioning |

The floating-point path also saves exact `camera.npy` and `blend.npy` arrays for offline replay. PNGs and their metrics use rounded 8-bit pixels. Compare like sizes and inspect the same region, especially when a background dominates the image. Camera and generated images are two inputs to a blend, so either can contribute detail. Use the measured changes to design a controlled replay before drawing causal conclusions. Captures can be large and contain private imagery. Keep them outside Git.

### Diagnose contrast and color drift

Compare the same source frame across the stages in `metrics.csv`. Start with `upload` and `generated` to see the change through ComfyUI. Then follow `blend`, `chroma` and `corrected` in order. Use visible image dimensions for the comparison. On a padded canvas the upload and raw files have extra rows.

| Column | What it measures |
| --- | --- |
| `mean_luma`, `near_white_pct`, `near_black_pct` | Mean 8-bit brightness and shares of pixels at or above 245 or at or below 10 |
| `hard_edges_pct` | Share of pixels where the brightest and darkest values in a 5 × 5 neighborhood differ by at least 100 |
| `zero_channel_pct`, `full_channel_pct` | Share of pixels with any RGB channel at 0 or 255, counting each pixel once per endpoint |
| `zero_red_pct`, `zero_green_pct`, `zero_blue_pct` | Share at zero in each channel. These can overlap. |
| `color_span` | Mean difference between the strongest and weakest RGB channels, in 8-bit levels |

These measurements use the entire rounded stage image. The existing texture measurements use the central region. Compare like resolutions. A saturated teal can have zero red while remaining quite bright. A hard outline can increase fine contrast while the small details in a surface disappear.

For a recursive comparison, keep the same starting PNG, reference, camera, seeds, denoise and prompts, including the same stabilization decisions. Check that the first uploads and predictions match. A difference between stages on one frame shows the immediate effect. The next prediction sees the processed image, so compare the entire continuation before attributing a cumulative change to a stage. An offline blend replay alone cannot establish that.

## Replay blending offline

Use this developer experiment with a floating-point capture from the previous section. Select generated steps for replay. A held step has only the camera, corrected image and reference because it skipped FLUX. The capture must include `camera.npy`, `blend.npy`, the reference, the visible generation and the final corrected PNG for each selected index. Use the original generation FPS. No ComfyUI, model, credentials or GPU is needed.

Run this in Linux or WSL, replacing the two paths with the capture folder and a new report folder. The optional example crops are for a 1536 × 864 shot. Remove them to study just the central 80% of another shot, or supply a name, left, top, width and height in pixels for each region.

```bash
root="$HOME/Videos/Visualizer"
python -m tools.blend_replay \
  --capture "$root/valley-diagnostics" --fps 4 \
  --report "$root/valley-blends" \
  --crop "Left stone" 320 390 320 240 \
  --crop "Right stone" 1080 175 300 252 \
  --crop Horizon 615 156 310 160
```

Open `index.html` in the report. Choose a region and two methods. Use the frame range below the images to loop a phase, play or step, and hold Space to alternate the right image between methods. Click the image to inspect the full PNG. Crops stay in screen coordinates. The player steps through available pairs, skipping gaps. The tool verifies the captured blend and corrected output against the recorded algorithm. Captures from before 19.3 use the weighted blend. New captures use guarded choice. Keep the report folder together and private. It contains six full-size PNGs per step.

| Method | Where the texture comes from |
| --- | --- |
| Weighted blend | The plain weighted average used as the baseline for all reports. |
| Camera detail | The incoming image after the camera move. |
| FLUX detail | The new model return. |
| Local choice | Whichever image has stronger nearby structure. Smooth areas retain the original blend. |
| Guarded camera | Incoming texture where the two sources agree on broad shapes. |
| Guarded choice | Require structure in both images, favor the incoming image on close calls, and ease back toward normal blending where shapes differ. |

All alternatives change only the fine brightness component above a Gaussian blur with sigma 2.5 pixels. Bounds limit the change to the input brightness range and RGB gamut at each pixel before the usual color and luminance correction. The patch comparison uses the magnitude of the difference between one- and 2.5-pixel blurs averaged over a neighborhood. These experimental thresholds are in pixels and 8-bit levels.

Compare the same shot at the same frame. Inspect bright ridges against dark backgrounds for halos or duplicate contours, and look for grain in smooth areas. The summary compares mean fine and medium contrast and camera-compensated change with the weighted blend. Only adjacent captured frames within the chosen range contribute to change. Higher change can mean motion, extra contrast or instability. The CSV has the absolute measurements. A stronger score can come from a false edge.

**Each frame is an independent replay.** The next input always comes from the original capture. The comparison cannot tell you whether detail will persist, compound or flicker in a recursive render.
