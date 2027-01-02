# Milestone 18 | Everyday rendering and wolf studies

[Development journal](../development-journal.md) · [Current project context](../project-context.md)

[WSL](#everyday-rendering-from-ubuntu-112-181) · [Reconnection](#reconnecting-to-an-existing-render-112-183) · [Full HD](#one-minute-of-miles-from-mars-at-native-full-hd-112) · [Wolf](#wolf-at-medium--directing-a-scene-change-and-keeping-detail-112)

## Wolf at Medium · directing a scene change and keeping detail (#112)

The owner liked the gradual change from fur to fractals but wanted the spiral to open into a crystal valley four seconds later. We compared two 20-second runs on v1.3.0 at 1536 × 864 with four source frames per second. The same starter, randomized seed sequence and camera plan produced 48 byte-identical opening PNGs. Both runs introduced Redux at 8 s, raised strength from 0.25 to 1.45 by 9.5 s, and faded it out at 11.5 s.

### A starting recipe for a radical change

In the first version the valley cue began at 13 s. Denoise rose from 0.50 to 0.62 and feedback blend from 0.70 to 0.78. The fractal pattern persisted. In the revision the curling edge became a quartz arch framing a river and two suns. The following settings worked here. They are starting points for another shot, not universal thresholds.

| Time | Zero-based frames | Denoise | Feedback blend | Intent |
| --- | --- | ---: | ---: | --- |
| 11.5 s | 46–47 | 0.52 | 0.72 | Clear Redux and let the opening form |
| 12 s | 48–51 | 0.78 | 0.92 | Give the new image most of the weight for one second |
| 13 s | 52–53 | 0.72 | 0.88 | Keep the valley prompt steady |
| 13.5 s | 54–55 | 0.65 | 0.82 | Ease back toward the existing structure |
| 14 s | 56–59 | 0.57 | 0.75 | Let the landscape settle |

Describe the destination explicitly. At 12 s we asked for a wide aerial view through the opening, turquoise quartz spires, a winding pink river and two suns. That gave the old geometry a role in the new scene. We also reduced color coherence to 0.24 and luminance coherence to 0.06, eased rotation toward zero and used 1.024× zoom per frame. The prompt, timing, camera and several strengths changed together, so this pair cannot isolate a required denoise or blend level.

### Catching a good frame before it drifts

The owner singled out source frames 0, 40 and 50. Both Medium boards used explicit denoise events. Adaptive decay was disabled. Frame 40 was on the descending Redux ramp. Frame 50 was still on the 0.78 plateau. The earlier luminance experiment preserved brightness and contrast while fine textures still simplified.

We measured the saved source PNGs before RIFE. The texture proxy is mean absolute grayscale difference from a Gaussian blur (sigma 1 px), excluding 154 pixels on each side and 88 at top and bottom. For comparison we applied the planned cumulative zoom and rotation once to the first frame of each pair with the renderer's floating-point bicubic camera. These are intensity differences on a 0–255 scale. Noise and edges also score highly.

| Frames | Cumulative zoom | Start | Camera only, one pass | Actual end |
| --- | ---: | ---: | ---: | ---: |
| 0 → 8 | 1.10× | 2.88 | 2.93 | 1.04 |
| 40 → 45 | 1.26× | 0.85 | 0.57 | 0.53 |
| 50 → 79 | 1.99× | 0.80 | 0.35 | 0.43 |

The opening loses fine texture well beyond what framing explains. Later, zoom alone can reduce visible intricacy by moving patterns out of view and enlarging the remainder. A similar score does not establish that the same structures survived. The PNGs contain the combined result, so they cannot tell us how much loss came from FLUX, blending or correction.

Next test the opening first. Measure the camera input, raw FLUX return, blend and corrected output separately on the same pass. Compare the current blend with a detail-preserving alternative offline before spending on another recursive run. For creative control, try a short hold from a chosen source frame, applying cumulative camera motion directly to it and releasing on the next cue. Test automatic selection against the owner picks before letting it steer generation.

## Wolf comparison · prompt alone and Redux (#112)

Both 10-second renders used the same 1792 × 1008 wolf starter downsampled to 1024 × 576, the same prompts, camera moves and sequence of randomized seeds (base seed 762913). Each ran 40 source frames at 4 FPS on a Modal L40S with v1.3.0, then RIFE produced 240 frames at 24 FPS locally. The only storyboard difference was the fractal reference at strength 1.55 from 4 seconds until 6 seconds.

| Source generation | Prompt only | Redux |
| --- | ---: | ---: |
| Total | 300.345 s | 322.803 s |
| Mean per frame | 7.51 s | 8.07 s |
| Approximate seconds per frame during the reference window | 6.7 | 10.7 |

We checked all 80 source PNGs against the worker reports. Frames 0–15 matched byte for byte across the two runs. At frame 16 the reference switched on while the prompt and denoise stayed steady. The wolf dissolved into branching blue and amber spirals. In the control the face held until the vortex prompt at 5 seconds. After the reference switched off at frame 24, the same valley prompt produced two different compositions. The Redux run developed separate crystal towers around a winding river. The control carried its circular vortex into a radial landscape.

Both versions worked creatively. Use a prompt and denoise change to carry a shape forward, or a brief reference to redirect the composition. Each frame feeds the next, so removing the reference can leave a lasting visual effect. The 22.458-second generation difference is one paired observation. To test smoother transitions next, ease the reference strength in and out. The longer Medium version changes resolution and timing too, so it is a creative follow-up rather than a controlled strength comparison.

## One minute of Miles From Mars at native Full HD (#112)

We used the first minute of the saved luminance storyboard, the original Redux references and a new dark 1920 × 1080 starter. The development checkout ran on one Modal L40S with an 8,400-second ceiling. The default release stayed at v1.3.0. The engine reflected four extra rows above and below the frame for FLUX and removed them before the next feedback step.

| Measurement | Result |
| --- | --- |
| Source generation | 240 frames in 5,398.8 seconds (22.5 seconds per frame) |
| Monitored remote time | 93 minutes 58 seconds |
| Estimated compute | $3.46–$3.82 excluding transfer and storage |
| Local finishing | RIFE, 24 FPS, 15 scheduled effects |
| Verified clean and effects exports | 1,440 frames each, 60 seconds, 1920 × 1080 |

The worker plan applied the desert prompt at zero-based frames 119 through 147 with changing seeds. Denoise fell from 0.74 to about 0.31 across that passage. Sampled frames showed a dark panel, ring and small forms instead of the earlier open desert. This run changed the starter and used randomized seeds, so it cannot isolate the impact of resolution. The owner rejected the result because the scene changed too little. For the next concept, test a new starter and storyboard in a short clip that includes the intended transition before paying for a longer run.

A fresh WSL terminal needed the project virtual environment even for status because the command imports Pillow through the render client.

## Modal storage cleanup (#112)

Local job history missed older runs in custom folders, so the storage view reads the two render volumes directly. The same ID can own an uploaded bundle and results. Both individual frames and their ZIP take space. Shared model volumes stay outside the inventory.

We verified 360 frames in three local ZIPs against remote completion hashes before removing the approved copies. The cleanup also removed eleven completed previews and rehearsals. After each job we checked that all other entries were unchanged. Remote job storage fell from 1,207,964,660 to 33,658,112 bytes. We kept the partial diagnostic and one older checkpoint. No worker was launched.

The pinned Modal client warns that environment-wide sandbox listing is deprecated. It currently covers both the shared render app and short-lived workflow apps. Revisit this guard when upgrading the client.

## Recovering a recursive sequence (#112, 18.4)

The previous worker copied a PNG when the next frame started. An interruption could leave the last completed frame behind, and PNGs alone could not establish the plan or seed identity. The runner now listens at the engine's checkpoint boundary and flushes the saved frame and its record to the private Volume. The same engine validation handles the original seed schedule, color reference and feedback state. The pinned image needs no change.

A simulated ComfyUI server interrupted the engine after two of four frames. The continuation restored both and issued only the two remaining prompts. All four PNG hashes and the seed sequence matched the uninterrupted run with randomized seeds, Redux and luminance coherence. A local CLI test also preserved the existing frame modification time and bytes after the original storyboard was edited.

Tests covered failed compatibility checks, cancellation, repeated requests and recovery with all frames present. The Modal worker, Volume synchronization and shared reservation were simulated. We did not run paid compute or test provider durability during a real worker termination.

## Reconnecting to an existing render (#112, 18.3)

A laptop disconnect can leave a paid worker running. We reused the saved request, worker ID and remote completion report. Keeping the output folder makes recovery independent of the original terminal and of later engine promotions. New jobs use the same ID for the request and default folder. Local shortcuts let custom output paths survive a change to the default folder.

Listing an existing Windows output directory from WSL found two previous renders, including the V3 trial. Status identified the finished video offline. Tests simulated a running worker, delayed results, a lost connection, exit code 137 and repeated retrieval. The client counts visible files on reconnect because replaying the original terminal timing can produce misleading estimates. We have not tested reconnecting to a live paid worker.


## Estimating a render before and during generation (#112, 18.2)

Frame messages arrive when work starts. Crediting the previous frame and waiting for successful exit avoids reporting 100% on failure. Modal can deliver several messages at once, so throughput uses worker timestamps. Local generation uses the monotonic clock. Neither path changes the engine image or storyboard.

The first estimate uses 60 seconds of overhead and 16.2 seconds per 20-step frame at 1536 × 864, scaled by pixels and sampling steps. The 120-frame example projects 2,004 seconds compared with 1,980.3 seconds for the historical development run. The model is approximate, particularly at other sizes and with changing references. We display the estimated cost of a full run separately from the cost at the selected time limit so that an insufficient limit remains visible.

Local and Modal checks used the same 30-second input. A 900-second limit produced a warning. A 3,600-second limit left room for the projected run. Tests use simulated frame logs, failure and local generation. No new GPU job or invoice was involved.

## Everyday rendering from Ubuntu (#112, 18.1)

We moved active development to a native Ubuntu checkout after the Linux launcher passed all 312 tests on a fresh clone. A clean Python environment exposed an import-order problem. The setup command now loads independently of the imaging libraries so it can report missing dependencies.

The render command uses one captured set of bytes to prepare a missing manifest and validate the job. An existing manifest still detects changed inputs. Per-user defaults stay separate from provider credentials. A saved time limit alone grants no permission to spend.

With temporary settings, both the local and promoted Modal checks planned 120 source frames, 720 video frames and eight effects for the same 30-second 1536 × 864 storyboard. Pressing Enter in a Linux terminal cancelled before the upload and left no job folder. Tests simulate an affirmative response and a single paid launch. No live inference was requested.

The original `--seconds` name made a cost control look like video duration. We kept it as an alias and now show `--modal-max-render-time` in setup and render help. A 3,600-second default and a 2,700-second override both produced the same 30-second playback plan. The override left the saved default intact. All 316 tests passed on Ubuntu.

## Linux and WSL parity (#113)

Windows, Ubuntu 24.04 on WSL 2 and the Linux test container produced identical serialized plans for all 120 source frames and eight finishing events of the approved 30-second bundle. Ubuntu validated the same manifest directly. Linux Git could not follow a Windows worktree's drive-letter gitdir, so the client now uses the existing public registry reader for those worktrees. A WSL preflight resolved v1.3.0 without uploading.

WSL exposed the NVIDIA GPU to CUDA diagnostics while Vulkan listed only llvmpipe. Passing translated paths to the existing Windows RIFE executable kept interpolation on the laptop GPU. A two-frame synthetic smoke test returned four frames at 4 FPS, encoded and checked in Ubuntu. This tests the client and finishing path. Local model inference and paid Modal execution were outside this check. The full offline container suite passed 312 tests.
