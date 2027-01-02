# Milestone 19 | Scene discovery and stabilization

[Development journal](../development-journal.md) · [Current project context](../project-context.md)

[Texture](#milestone-191--testing-texture-peaks-against-owner-picks-125) · [Blending](#milestone-193--recursive-crystal-valley-trial-125) · [Living holds](#milestones-1953-and-1954--keep-the-scene-alive-125) · [Readiness](#milestone-1955c--a-stable-image-can-still-be-the-wrong-scene-125) · [Viewpoint](#milestone-196--a-new-viewpoint-broke-the-radial-pattern-125)

## Milestone 19 · Review and integration (#125)

The live renderer and diagnostic reports now share one selector. Only the reports compute edge density, entropy and local contrast. Replaying 192 verified frames from the approved reference, the failed ending and the revised canyon reproduced every saved decision, score and evolution step. The Windows Docker validator needed the scene timing module in its build context. An isolated rebuild accepted the example locally and correctly declined it for the current Modal engine.

All 422 tests passed in WSL and from an extracted archive in the offline Linux release test container. This verifies the checkout. The next release still needs a versioned Modal inventory for the scene modules and the CPU matcher, a candidate rehearsal and a comparison against the approved local take.

## Milestone 19.6 · A new viewpoint broke the radial pattern (#125)

The artist approved the revised wolf detail and fractal transformation. The following graphic pattern completely missed the intended cavern. Preserve the approved opening when testing a different ending.

**Change one input.** The transition starts at source frame 40, but the destination prompt first conditions generation at 46. The new branch reused identical PNGs through 45, including the six transition frames. We verified all 64 seeds and the entire plan against the previous take. Only the destination text changed, both for generation and for the CLIP check. The prompt placed the viewer inside one opening, facing outward, with cliffs at the sides and a river leading from the foreground to a distant horizon. The peak remained 0.72 denoise and 0.87 feedback blend. We kept the existing transition and elaboration prompts.

**Result.** A river and horizon appeared on frame 46. The selector settled on frame 49 (12.25 s). The layered walls and pink river survived through frame 63. The view became an open crystal canyon with one prominent sun. The enclosing arch and twin sunset of the intended composition are still missing. Replaying the checks with both versions of the destination text produced the same decisions for each set of images. Both rejected the failed take and selected 49 in the new take. This checks the effect of changing the label on selection. It does not isolate which words mattered.

**Authoring lesson.** When a new setting inherits the previous layout, specify where the viewer stands, what frames the view and what leads the eye into the distance. Try this before increasing transformation strength. Here, a prompt change was enough to recover depth in one seed sequence. We stopped after 18 new local ComfyUI generations. No stronger pulse was tested. RIFE playback verified at 384 frames over 16 seconds, with an eight-second comparison from the same point in both takes.

**Artist review.** The artist approved the revised canyon ending. The [authoring guide](../storyboard-authoring.md#compose-the-destination) now explains viewpoint, framing and depth. The public example uses the revised destination text and remains usable without a reference image. The approved take used a private fractal reference for the earlier transition.

## Milestone 19.6 · A spiral arrived, the valley did not (#125)

One local 16-second ComfyUI run combined the restored color and luminance defaults, staged transitions with 14 frames of Redux guidance for the spiral, and the CPU CLIP readiness check. The three-scene board reused the earlier simple take's starter, all 64 seeds, resolution (1024 × 576) and 4 FPS generation rate. The hand-authored reference has different seeds, timing, camera work and resolution (1536 × 864). Treat it as an artistic target. Several things changed together in the new take.

**What the artist can see.** Fine strands stayed visible over the wolf's forehead. The spiral formed two seconds after the cue in both successful transitions, at source frame 28 here and 40 in the reference. Blue curls and amber rosettes continued evolving through release. Some fine beads softened. The next transition changed the materials but kept the radial layout. Three glowing openings and channels turned into a flat geometric pattern. The reference had opened onto a river and a distant horizon. All frame numbers start at zero.

**What the engine decided.** Replaying the new PNGs with timing and visual checks alone selected 28 and 50. With CLIP, the live run selected 28 and declined the entire second window. None of frames 46–55 gained the required 0.015 in destination similarity over frame 39. Generation continued on schedule without anchored elaboration. This replay isolates the selection decision, not how later frames would have looked. Declining to reinforce a missed transition cannot redirect it.

**Measurements.** At frame 60 mean HSV saturation was 47.9% versus 18.2% in the earlier simple take and 46.5% in the reference. The new take's central fine-detail measure fell from 2.38 to 1.85 between frames 28 and 39. The largest single change in mean brightness across frames 28–33 was 1.7 on a 255-point scale. These are diagnostics, not quality scores. Source generation took about 27m 19s (25.6 s/frame). The guided frames averaged 31.4 seconds and the other frames after the opening averaged 23.8 seconds. All three 64-frame checkpoints verified. RIFE produced 384 frames at 24 FPS. The local comparison pairs the shared seconds of each cue at normal speed.

**Next experiment.** Keep the spiral and branch from 39. First change only the destination wording to specify a wide view through one opening with a river receding to a low horizon. If needed, separately test the strength of the change. The reference used four consecutive wide-view frames at 0.78 denoise and 0.92 feedback blend. The new destination peaked at 0.72 and 0.87 for two frames. Keep the readiness test fixed. Creative review is pending.

## Milestone 19.5.5c · A stable image can still be the wrong scene (#125)

The realistic wolf at frame 24 had plenty of detail and had slowed down. The original selector was answering a useful question about stability. The missing question was whether the new image matched the artist's destination. A larger threshold for layout change alone would have put the decision between the failed wolf (0.37) and the approved spiral (0.41) on these examples.

**Decision.** Keep the composition, detail and motion checks. Let an optional CPU CLIP model veto a candidate in a new local scene. Compare each eligible image with both prompts and measure the improvement in destination similarity over the source image immediately before the cue. Initial thresholds are a cosine advantage of 0.01 over the outgoing description and a gain of 0.015 over the pre-cue view, both for two consecutive source frames. These are working heuristics from a small replay set. Cosine scores are not probabilities.

Give a change at least 0.75 seconds and two source intervals to develop. Wait for the destination prompt and a subsequent frame. Leave two ticks before the next boundary. A failed search leaves generation running on the planned cues without reinforcing a rejected image. No retries, extensions or extra FLUX calls. The opening, explicit holds, older checkpoints and existing hand-authored prompt timelines retain their original behavior.

**Offline replay.** We verified the archived PNGs and plans before measuring them. The failed simple take used its own original descriptions. For the two hand-authored reference takes we used the newer three-scene descriptions as labels on the original search windows. We applied the new checks in memory to the saved images. The separate cavern branch shares the first transition with the continuous take.

| Window | Previous anchor | Timing and visual checks | With local CLIP |
| --- | ---: | ---: | ---: |
| Simple wolf to spiral | 24 | 24 | No anchor |
| Continuous reference to spiral | 40 | 40 | 40 |
| Continuous reference to cavern | 52 | 52 | 52 |
| Cavern branch to cavern | 52 | 52 | 52 |
| Simple take to cavern | 41 | 43 | 43 |

The failed frame 24 favored wolf (0.304) over spiral (0.265). Approved frame 40 favored spiral (0.254) over wolf (0.213). The absolute spiral score was actually higher for the wrong image. The comparison with the outgoing prompt was crucial. The rejected cavern still registered as a cavern. Recognition cannot judge the artistic detail of the stone.

**Engineering evidence.** Both Windows and WSL ran local CPU matching in isolated Python environments. The model and tokenizer are pinned by revision and checksum. Both comparison boards passed preflight at 64 FLUX calls, including all 14 planned Redux steps on the guided version. The original two recipes and saved decisions also matched unchanged on their normal paths. All 420 tests passed, including false arrivals, delayed confirmation, abstention, cue boundaries, missing model files and interrupted recovery. The interactive comparison stays with the private source frames.

A replay cannot show how a rejected anchor would change the next generated image. Compare fresh short takes with and without the fractal reference before judging visual success. No GPU, remote inference or deployment was used for this step.

## Milestone 19.5.5b · Give the destination its own prompt (#125)

The failed spiral cue kept naming the wolf. By the time the prompt described only the spiral, the renderer was already reinforcing a wolf. The [scene authoring guide](../storyboards.md#guide-a-transformation) now treats `scene` as the view the artist wants to reach. An optional `transition_prompt` describes a connecting image, such as an iris curling into filaments. The existing `elaboration_prompt` describes what moves after arrival. These are artist or authoring-agent choices. The renderer does not rewrite them.

A later scene borrows the approved spiral's rise and fall in denoise and blend. It pushes the camera in gently and relaxes it again. A reference attached to that cue can follow the original Redux pulse. Keeping the same sampler curve with and without an image makes reference guidance a single variable to compare. Explicit camera moves, sampling edits and manual reference strengths still work. The engine compresses the steps to fit the next cue and leaves the duration, seeds and frame count alone. The opening and palette defaults from 19.5.5a remain in place.

At four source FPS with enough room, the iris gives way to the destination after six frames. The selector measures the change throughout, but cannot choose the connecting image. The automatic reference clears after fourteen frames. Selection can still reinforce the wrong subject once the destination prompt starts. That remains a question for 19.5.5c.

**What we verified locally**

- All 14 planned Redux steps matched the approved reference's denoise, blend, reference image and strength. The automatic zoom is a simpler camera move. The detailed recipe retains its own rotation, zoom, timing and additional prompts.
- The [three-scene example](https://github.com/bmantoni/thematic-evolution-ai-video-generator/blob/258b813a75573a2bac94c633147ca7795246dae4/docs/examples/crystal-scenes.json) and a private variant using the fractal reference both passed local preflight. The only differences between their 64 planned source frames were the reference and strength on frames 20–33. The first destination starts at 26, the cavern cue at 40 and its destination at 46. These are prompt times. Actual arrivals depend on generated images.
- Both original 64-frame plans matched. Replaying their saved images recovered the same anchors at 40 and 52 and identical stabilization settings. Earlier scene defaults also reproduced their previous plans. All 413 tests passed in WSL, including interrupted resume, manual controls and short musical cues.

No new images were generated. Keep the private comparison pair, failed control and approved takes separate. Review a short render before judging the visual result.

## Milestone 19.5.5a · Restore color and brightness in new scenes (#125)

Use the approved opening's 0.58 color and 0.16 luminance coherence at time zero. Use the spiral arrival's 0.32 and 0.12 for later scenes. These starting values simplify the changing strengths of the detailed take. The artist can still choose either channel independently, including zero, and that choice carries forward. Positive luminance uses the floating-point feedback path again.

**Protect the previous work.** Keep plain prompts, manually tuned transitions and camera holds intact. The local renderer records the defaults used for new scene checkpoints. Direct recovery of an older checkpoint rebuilds the old plan and verifies its signature. The CLI still requires the engine that started a job.

**Offline verification.** The original cavern and continuous takes both reproduced all 64 planned cues exactly. The saved PNGs yielded anchors 40 and 52 again, including the camera-only first hold on the cavern branch. The prompts, phases, skipped calls, denoise, feedback blend and anchor weights matched. In the simple board, the only planned differences across 64 frames were the two coherence channels. Both bundles passed the local CLI check. All 404 tests passed in WSL, including explicit zero, musical cues, interrupted recovery and pixel equality with manually entered settings using a test sampler.

The failed take remains the control. Actual choices depend on generated images. We have not measured the new palette, solved the missed spiral or validated the cavern in a new render. Keep seed sequence, resolution and camera fixed when evaluating this change.

## Milestone 19.5.5 · What the simple storyboard lost (#125)

The artist rejected the 16-second local take. Fine fur lasted longer in the opening, but the palette drained away, the intended fractal became a realistic wolf, and the cavern looked soft and flat. I called the cavern successful because a river and a tunnel appeared. That missed the creative target. The approved cavern had intricate stone, colored light and surreal movement within a recognizable composition. Keep it as the reference.

**Where the two runs diverged.** The starter files and base workflow matched byte for byte. The detailed take used 1536 × 864, staged prompts, a fractal Redux pulse, camera changes and a different seed sequence. The 1024 × 576 board lost those cues. Its new scene shorthand supplied denoise and blend but inherited zero color and luminance coherence. This disabled palette correction and the floating-point luminance path. The earlier successful Low runs, including one with prompts alone, show why resolution or Redux alone cannot explain the result.

| Source frame | Reference mean saturation | Simple mean saturation |
| --- | ---: | ---: |
| 0 | 54.8% | 54.1% |
| 24 | 50.5% | 37.7% |
| 41 | 47.6% | 21.8% |
| 60 | 46.5% | 18.2% |

These are whole-frame means of the OpenCV HSV saturation channel on saved PNGs, divided by 255. The shots differ at those times. Saturation documents the drift, but cannot measure palette fidelity or isolate a cause.

- At 5 seconds the new prompt still named the wolf. The engine jumped to 0.78 denoise and 0.92 feedback blend. At frame 24 it recognized slowing change in a detailed new wolf and reinforced that wolf through frame 39. A stable composition does not tell us whether the subject arrived.
- At 10 seconds the cavern arrived abruptly. The second generated image, frame 41, became the anchor through 63. The approved take allowed five images before settling on frame 52. The new anchor was soft in the source PNG before RIFE or encoding. A long hold can preserve a poor choice.
- Replaying the approved takes proved the scheduler could recover their decisions with the original artistic controls intact. It did not test whether a few scene descriptions supplied those controls. Future comparisons need both a regression check and a creative review.

**Correction sequence.** Restore the palette and brightness defaults first (19.5.5a). Then choreograph the transition, including prompts, camera, denoise and optional reference guidance (19.5.5b). Finally test when to stabilize and when to keep searching (19.5.5c). Compare a single change at a time with matched inputs, resolution, seeds and timing. Preserve both original takes and the unsuccessful control.

## Milestone 19.5.5 · The evolving cavern is the reference (#125)

The artist approved the living cavern. Enough of the stone structure survived for the eye to follow it, while the surreal movement felt like a natural starting point for another transformation. Preserve that balance. A perfectly still image and a high detail score each miss part of the goal.

New local [scene descriptions](../storyboards.md#describe-a-scene-and-let-it-evolve) use generative stabilization by default. The artist supplies a subject and time, optionally a small action within that world. The engine decides when the new composition has arrived, reinforces it as the camera moves and lets it go on the way to the next cue. A longer scene stretches the middle of the motion curve. The opening starts from the first generated image. Later searches can abstain. Exact camera holds and conventional prompt timelines remain available.

**Preserving the reference.** For both approved takes we removed the manual generative search and hold lengths in working copies, kept the authored sampling and Redux cues, and moved the elaboration text onto the transition. Both 64-frame plans matched their saved originals exactly. Replaying the saved PNGs recovered 40 and 52 with the same phase, prompt, denoise, blend and anchor weight on every evolving step. The separate cavern branch kept its earlier camera-only fractal hold. The original outputs and checkpoints stayed intact.

**Before the creative trial.** The [three-scene starter](https://github.com/bmantoni/thematic-evolution-ai-video-generator/blob/258b813a75573a2bac94c633147ca7795246dae4/docs/examples/crystal-scenes.json) uses simpler prompts, automatic strengths and a longer period of elaboration. Its offline check schedules 64 calls and 384 playback frames, as does the detailed reference. All 400 tests passed, including interrupted generation with a moving camera. The next creative test should check whether a new take keeps fine structures and a sense of motion through the longer middle, and whether the next transformation still reads clearly. No new GPU work or deployment for this step.

## Creative direction · Give a new scene time to develop (#125)

**The artist describes what happens. The engine takes responsibility for making it happen gracefully.**

The artist liked the automatic choices in the Crystal Valley trial. The sudden stop and restart of changing shapes drew attention to the hold. Continuing generation indefinitely had its own cost. Complex shapes gradually gave way to simpler ones. A scene needs both continuity and room to change.

| Phase | Artistic intent | Engine responsibility |
| --- | --- | --- |
| Transform | Introduce a new subject or world. | Allow decisive change and watch for a convincing new composition. |
| Settle | Give the arrival a moment to register. | Ease the change down, keep the selected detail and hold briefly while the camera moves. |
| Elaborate | Let something happen within the established scene. | Favor small, coherent changes such as light traveling through crystal or a river beginning to move. Preserve the scene's identity. |
| Release | Make space for the next idea. | Gradually loosen stabilization while respecting the next authored cue or musical accent. |

Aim for useful defaults and a simple storyboard. Let artists supply subjects, timing, optional elaboration prompts and precise overrides. Keep the choice of curves, thresholds and intermediate steps in the engine. The four phases guide its behavior. Artists need not write four events for each scene.

Study timing first using existing frames (19.5.3). Test actual generation within the scene separately (19.5.4), then connect the phases with minimal author input (19.5.5). Compare against a continuous run and a hard hold before changing defaults.

## Milestones 19.5.3 and 19.5.4 · Keep the scene alive (#125)

The artist found the playback easing difficult to see and values the original camera holds, especially the rock detail in the new cavern. The creative goal is to keep that identity visible while allowing small changes within it. We combined settling, elaboration and release in one local ComfyUI experiment. The earlier holds remain available.

### What changed during generation

An optional [elaboration prompt](../storyboards.md#let-the-scene-keep-changing) activates the experiment in a local adaptive window. We wrote the prompts for these takes by hand. One described light moving along beaded spiral ridges, the other described river ripples and glints in the cavern. Automatic prompt writing remains a future idea.

After selecting an anchor, the engine continues generating. It applies cumulative camera motion to the original anchor, mixes it with the moving previous frame using guarded blending and feeds the result back into FLUX. Denoise and feedback blend descend toward 0.33 and 0.30 as anchor weight rises toward 0.48. They then ease toward 0.43 and 0.49 while the anchor weight falls toward 0.30. The last third returns to the current timeline prompt, relaxes the anchor toward zero and approaches the strength of the next cue. These are experimental targets inside the engine. The storyboard supplies the creative direction.

### What we compared

Both 16-second Medium takes used the saved Crystal Valley opening, four source frames per second, the original camera, seeds and reference schedule. The first search opened at 8 seconds. The next began at 12 and ended at the 15-second flight cue. Each selected interval could last up to two seconds. We kept the previously accepted adaptive render intact as the camera-only comparison.

- **Same cavern.** We verified and reused the exact source images through 52. Eleven new FLUX calls continued from there. In the new version the reflected light and near shoreline changed subtly by 56 while the arch and mineral clusters remained recognizable. The shoreline and crystal contours shifted more by 59. Some crystal edges softened. The method does not guarantee that motion stays within the requested objects.
- **From the fractal.** We reused the opening through 40 and made 23 new calls. At 44, the outer rosettes and small spirals were still visible. By 47, larger ribbed forms were opening toward the next subject. The valley prompt took effect at 48. The selector chose 52 again, this time with two suns and a more angular crystal wall. The flight cue still ran at 60. The matching index does not mean identical images.

| Source frames | Fractal, continuous take | Cavern, matched take |
| --- | ---: | ---: |
| Selected frame (40 or 52) | 17.52 | 10.93 |
| First settling step | 8.97 | 6.88 |
| Four steps in | 2.85 | 2.33 |
| Last step before release cue | 11.78 | 4.24 |
| Release cue (48 or 60) | 16.23 | 4.56 |

These are mean absolute brightness changes after compensating for camera motion. The same cavern with a camera-only hold dropped to 0.23 immediately. The live version slowed down over several steps and continued changing. The strongest remaining abrupt change in the fractal release was from 5.02 at 46 to 11.78 at 47. Check this moment with the artist before adjusting the curve. The experiment changed multiple controls together, so it cannot isolate the effect of the wording alone.

Continuing from frame 40 used 23 calls compared with nine for the earlier camera holds. The extra 14 calls are the cost of continuing generation inside both intervals. Both full videos decoded to 384 frames at 24 FPS. The four- and eight-second comparisons decoded to 96 and 192 frames. All 391 tests passed. No Modal work or release changes. The artist approved the evolving cavern as the creative reference for 19.5.5.

## Milestone 19.5.3 · Easing the start and end of a hold (#125)

The [offline comparison](../frame-analysis.md#compare-smoother-holds) reused the 19.5.2 adaptive sequence, including its RIFE frames. It changed the rate at which shapes developed while keeping the camera on its planned path. The shorter ramp kept every source image on its tick. The wider ramp eased over half a second and borrowed the final quarter-second of each hold for the release. It preserved the selected frames at 10 and 13 seconds and the first new frames at 12 and 15 seconds.

We measured frame-to-frame brightness change after camera compensation. To catch a jolt that simply moved earlier, we compared the largest step in that measurement from half a second before each cue through one playback tick after it. Smaller values suggest a more gradual transition. This is a proxy for sudden change, with no direct measure of artistic preference or sharpness.

| Moment | Original | Every source frame | Wider ramp |
| --- | ---: | ---: | ---: |
| Fractal settles, 10 s | 3.61 | 2.07 | 1.66 |
| Fractal releases, 12 s | 4.66 | 2.18 | 1.00 |
| Valley settles, 13 s | 2.80 | 1.71 | 1.48 |
| Valley releases, 15 s | 1.34 | 1.02 | 0.99 |

The wider ramp is most promising for the fractal release. The difference between the two options at the valley release is small. The tradeoff is anticipation. A change that starts early could weaken an intentional accent. Look for that and temporary softness in the changing branches before choosing a default. This study uses a short look ahead during finishing. It leaves the generation loop, camera holds, storyboards and existing renders unchanged.

All 64 source images matched the saved interpolation at the expected times. All five exports decoded to 384 frames at 24 FPS. All 387 tests passed. No further generation was needed. Artist review is pending.

## Milestone 19.5.2 · Does holding the fractal change the valley? (#125)

We used the first 16 seconds of the Medium Crystal Valley board at four source FPS. Both local runs imported the same verified original frames 0–40. This preserved the exact fractal the artist picked. The selector replayed that prefix starting its search at frame 32. No artist picks entered the renderer. This tests a continuation from that composition. It leaves open which composition a fresh run with guarded blending would reach.

From frame 41, both runs used the local ComfyUI workflow, guarded feedback, matching per-frame seeds, prompts, camera and sampling settings. The only storyboard additions in the adaptive version were two four-second search windows beginning at 8 and 12 seconds. Each could hold for up to two seconds. Both runs kept the original valley cue at 48.

| Source frame | Continuous local run | Adaptive local run |
| --- | --- | --- |
| 40–47 | The outlines grew more regular and some fine branches disappeared. | The selector picked 40. The moving view kept the original branching rim through 47. |
| 48–50 | At 50, a ring of column tops and cracked stone framed a river. Change was down 21.8% from its peak. | At 50, a river and two suns were visible through an arch, with a glowing opening on the left. Change was down just 3.5%. |
| 52–59 | Offline scoring would already have picked 50. The actual run generated every frame. | At 52, change was down 30.8%. The selector held the new valley view through 59. |
| 60–63 | The flight prompt took effect at 60. | FLUX resumed on the same cue. The camera approached the river between the crystals. |

The first hold changed the composition and moved the second decision half a second later. The valley was already recognizable before that decision. A detector of settling cannot tell us which composition an artist prefers. Compare the two versions at 50 and 52. After 52 both holds influence the result.

A second lesson concerns texture. At 47 the held view retained the small branching forms even though its fine-band measurement was 0.492, below the continuous version's 0.609. Zoom changes the scale and framing of detail. Preserving structure and increasing a sharpness score are different goals.

The adaptive continuation used nine local FLUX calls versus 23 for the control. All 14 skipped frames matched direct cumulative camera transforms of their anchors pixel for pixel. Both 1536 × 864 RIFE exports decoded to 384 frames at 24 FPS. The side-by-side comparison covers seconds 8–16 and decoded to 192 frames. Both runs shared one GPU queue, so their wall times do not measure the speedup in isolation.

The [experimental setting](../storyboards.md#let-the-renderer-choose-when-to-hold) is opt-in for local `chain_flux.py`. All 381 tests passed, including selection, abstention, adjacent windows, conflicting holds and interrupted renders. No release or deployment changed. Artist review is pending.

## Milestone 19.5.1 · Catching a scene as it settles (#125)

The artist preferred the first intricate fractal and a valley where the basalt still had fine stone texture. We knew those preferences going into the study. The [offline search](../frame-analysis.md#find-a-frame-to-hold) received two four-second windows from the storyboard at 8 and 12 seconds. It processed verified source PNGs in order, then loaded the artist's notes. Both Medium runs used four source frames per second.

| Crystal Valley | Artist | First ready | Change below peak | Score |
| --- | ---: | ---: | ---: | ---: |
| Fractal | 40 | 40 (10 s) | 20.4% | 76.0 |
| Valley | 50 | 50 (12.5 s) | 21.5% | 83.0 |

Frame 34 had strong texture but only 0.021 layout difference from the preceding wolf view. At 48, the change into the valley was at its peak. Frame 49 cleared the score threshold but change had fallen only 16.5%. Both choices were possible as soon as the frame arrived. The strongest readiness scores came later, at 47 and 56, when the artist had already observed simplification. Waiting for the highest score would have lost the opportunity.

The Fractal Hold control shared the first transition and selected 40. It never cleared the layout threshold during the weaker second transition. Across both windows, changing the required slowdown to 15% produced 40 and 49 on Crystal Valley. At 25% the picks became 41 and 52. Both default matches are close to the cutoff. Two known examples and a shared opening provide limited evidence for other scenes, resolutions or the new feedback blend.

Two hypothetical two-second holds would each replace seven calls after the anchor. Each search used the original sequence. Holding 40 would change the input at 48, so finding 50 again is an open question for recursive testing. There was no generation or change to rendering behavior.

## From a scene idea to an editable storyboard

The owner found the explicit hold subtle but useful. The earlier guarded blend also changed which structures survived. Keeping a ring of round stones around an opening mattered more than a general increase in sharpness. That gives us a better question for the artist when revising a take. Which feature should survive the next change?

The owner wants to describe scenes and musical moments, then tweak a draft. The [authoring guide](../storyboard-authoring.md) asks the agent to connect scenes through a shared feature, give a new scene time to register, and propose a specific action within it before moving on. A musical arrival can need a lead-in. The scene plan makes that distinction visible before the agent translates it into ordinary timeline entries.

A future skill can guide that conversation using the same guide, ask for missing inputs, and revisit favorite frames after a preview. We kept a single storyboard format and added an [eight-bar example](../examples/wolf-valley-forest.json). The offline checks verified the bundle and cue timing, including 53 FLUX calls in the plan and three post effects. The example has not been rendered.

## Milestone 19.4 · Giving a composition time on screen (#125)

The owner identified an important result in the recursive comparison. The small round stones around the inner rim persisted longer with guarded blending. In the original blend they had quickly given way to ribs. Blending changed the structures FLUX continued to develop as well as their sharpness. That observation prompted the decision to make guarded choice the default for new partial blends, without adding another storyboard setting. A direct replay of all 24 saved ComfyUI returns matched every input and output of the approved guarded trial pixel for pixel. Existing checkpoint resumes keep their starting algorithm. Published releases are unchanged.

A [camera hold](../storyboards.md#hold-a-scene-while-the-camera-moves) gives the author control over how long a chosen scene remains on screen. Each view samples the same anchor with cumulative camera motion. The starter can appear immediately at time zero. A generated anchor is the normal output of its cue and counts toward the hold. The timeline keeps moving in both cases. The release receives the last held view.

For the local six-second comparison we added a two-second starter hold to the same frame 50 storyboard. All other resolved cues and seeds matched. The first eight source frames matched direct camera transforms of the starter pixel for pixel. Sampling resumed at exactly two seconds with the prompt for gold cracks. This saved eight of 24 FLUX requests. Both the finished render and comparison decoded to 144 frames at 24 FPS. The original starter appears at step zero in the hold, so the camera makes one fewer initial zoom step than in the continuous run.

| Moment | Guarded throughout | Guarded with starter hold |
| --- | ---: | ---: |
| Last held step, 1.75 s | 87.6% | 96.0% |
| First generation after release, 2.00 s | 86.0% | 87.2% |
| Next generation, 2.25 s | 83.9% | 83.7% |

The two stone crops' fine contrast converged quickly after release. What the hold buys is time with the exact composition, plus fewer model calls. The rim still had closely packed round stones at 3.75 seconds. By the end the lower rim kept them while the top became a smooth arch with thin downward spikes. The gold seams followed the path. A hold cannot guarantee which structures FLUX carries forward after it ends.

The full local suite passed 367 tests. Coverage includes interrupted holds with camera motion and reference changes, a generated anchor followed by a new cue, seed continuity, old checkpoint behavior and skipping sampling in the estimate. The local trial used no Modal compute. Creative review remains open.

## Milestone 19.3 · Recursive Crystal Valley trial (#125)

A single offline step was hard to distinguish by eye. We used a temporary local runner to apply guarded choice at every feedback step, including the stronger prompt. The production renderer and storyboard settings remain unchanged. This experimental checkpoint must stay separate from ordinary resume jobs because its plan does not encode the experimental blend.

The starter, archived ComfyUI workflow and all 24 planned cues including seeds matched the original six-second Medium run. The first raw generation matched pixel for pixel. The first corrected frame matched the offline guarded replay. The fresh local run took 20 minutes 24 seconds to generate. We verified both the finished render and the comparison at 144 frames, 24 FPS and six seconds.

| Source step | Original blend | Guarded choice |
| --- | ---: | ---: |
| 0 · first feedback | 86.9% | 95.1% |
| 3 · fourth step | 67.9% | 90.1% |
| 7 · last step before prompt change | 54.5% | 87.6% |
| 15 · stronger prompt | 59.1% | 90.4% |
| 23 · final step | 65.2% | 111.3% |

Each number averages the two stone crops' fine brightness contrast relative to their own starter values before interpolation. Across the first eight steps the guarded run averaged 33.1% more fine contrast and 12.7% more medium contrast than the original. Camera-compensated fine-detail change rose 1.7% over those seven intervals. At step 7 the original had smoothed the pillar tops and cleared much of the path. Guarded choice showed irregular stone surfaces and many small pebbles.

Later the paths and inner rim diverged. The guarded scene gained a dense band of stones, and the light followed the winding path. It still developed regular rows of cylinders. Fine contrast can exceed the starter score because new edges count. Across steps 8–23, camera-compensated fine-detail change was 44.6% higher. Motion, contrast and flicker can all contribute. Check the late movement with the owner before deciding when to enable this technique. The result supports testing texture preservation and deliberate composition holds as separate controls.

## Milestone 19.3 · Preserving texture without doubling edges (#125)

All 24 Crystal Valley pairs reproduced the original float mix and corrected pixels exactly. We replaced the fine brightness component in five different ways, kept the same correction stages, and compared each result with its own recorded baseline. The first eight steps are the intended hold. The two stone crops from 19.2 carry equal weight. The percentages compare means across those crops and steps. Frame change uses the seven adjacent pairs within the hold after compensating for camera motion.

| Method | Fine contrast | Medium contrast | Change in fine detail between frames | Fine contrast in smooth areas |
| --- | ---: | ---: | ---: | ---: |
| Camera detail | +8.9% | +2.3% | +13.7% | +13.9% |
| FLUX detail | +11.3% | +1.4% | +90.7% | +29.6% |
| Local choice | +13.7% | +6.8% | +42.2% | +1.0% |
| Guarded camera | +2.6% | +0.7% | −4.2% | −0.2% |
| Guarded choice | +7.7% | +3.4% | +13.3% | 0.0% |

Fine contrast makes the pebbles and pillar tops a little easier to distinguish. The strongest score also rewarded false structure. In a synthetic 160-level edge displaced four pixels, local choice introduced a 44-level reversal between the two edge positions. Both guarded approaches avoided that reversal. They can still inherit a double contour from the normal blend. Smaller reversals under two levels remained for guarded choice in some lower-contrast cases. On a flat patch with noise in just one source, guarded choice fell back to the normal blend.

Guarded choice requires small structures in both images, prefers incoming detail unless the new patch is at least 25% stronger, and reduces the effect as the broad shapes diverge. During steps 8–23 it gained 4.5% fine contrast with 3.9% more frame change on the stone. Across both phases, the largest absolute shift in mean brightness for either stone crop was under 0.08 of 255 levels. Average absolute chroma change stayed under 0.18 levels in each phase. During elaboration, 0.53% of pixels fell more than two brightness levels outside both inputs after correction, compared with 0.31% for the baseline. Inspect bright edges on release.

Take guarded choice forward as a candidate for a short matched recursive comparison. Include the current blend as a control. Monitor motion, halos and noise as well as detail. Each [offline replay](../frame-analysis.md#replay-blending-offline) sees the real baseline's previous frame. Increased frame change includes legitimate motion and extra contrast. The measurements cannot establish long-term retention or visible flicker. There is no change to engine behavior or checkpoints.

## Milestone 19.2 · What happened to the stone in Crystal Valley (#125)

We started a fresh local ComfyUI run from a byte-identical copy of the owner's frame 50. We captured all 24 source steps at 1536 × 864 and 4 FPS. Each corrected image matched its checkpoint pixel for pixel. RIFE and encoding came afterward. The finished six-second video passed the 144-frame decode and timing checks. This experiment tests the new storyboard with fresh random seeds. It cannot reconstruct the intermediate images of the earlier wolf run.

The first eight steps tried to hold the valley with denoise 0.30, 48% new image and a gentle zoom. The blend had less fine texture than **either** input on all eight steps in both stone crops. On average per step, the raw return scored 103% of the camera input on each side. The blend scored 87% on the left and 89% on the right. Color correction, rounding and luminance adjustment together brought those numbers to 91% and 94%. Repeating the zoom alone did not reproduce the early loss.

| Fixed screen crop | After 4 steps | After 8 steps | After 24 steps |
| --- | ---: | ---: | ---: |
| Left pillars and pebbles | 66% | 50% | 68% |
| Right pillars | 70% | 59% | 63% |
| Horizon and channel | 80% | 75% | 65% |

Each percentage compares a crop with its own starter score. We used the mean absolute difference from a one-pixel Gaussian blur in floating-point brightness. The camera and blend calculations used the captured float buffers before rounding. The probe's standard CSV uses rounded grayscale. The crop rectangles in pixels, measured from the top left as x, y, width, height, were (320, 390, 320, 240), (1080, 175, 300, 252) and (615, 156, 310, 160). Zoom moves features through these windows. New edges, noise and resampling can increase scores.

Two things happened. Averaging slightly different edges erased local contrast, and the next generation received that softer image. Later, even the raw return at 3.75 seconds showed increasingly regular columns and an ornamental path. The light followed the paths more than the requested hairline stone fissures. Strong new edges earned points while the irregular stone shapes disappeared. The raw return includes the entire ComfyUI round trip and inherits the feedback history, so we cannot isolate a model or decoder effect here.

For 19.3, first replay these same pairs offline. Blend the broad shapes and take coherent fine texture from one input at a time. Check the little stones and pillar outlines for double edges, halos and flicker. A separate anchor test in 19.4 can address the loss of the original shapes during a hold. Keep the private captures outside the repository.

## Crystal Valley · Giving a new scene time to develop (#125)

All the owner's frame numbers below refer to the revised Medium **Crystal Valley** render at 4 source FPS. The comparison labeled Fractal hold is a separate render.

| Frames | Owner observation | Creative intent |
| --- | --- | --- |
| 0–11 | The change is gradual. By 11 almost all the forehead fur has gone and the wolf looks cartoonish. | Keep the fine material texture while the camera moves. |
| 34 | The intricate geometric fur still reads as the wolf. | Let the transition continue even though a texture detector found a peak. |
| 40–47 | At 40 the fractals have arrived. Their intricate branches simplify almost immediately during 41–47. | Give this new composition the remaining two seconds before the next cue. |
| 47–50 | The largest change is from 47 to 48. At 50 the stone is finely textured and the background is especially interesting. | Let the new scene establish itself before selecting a frame to hold. |
| 51–53 | These variants still work, though the owner prefers 50. | Preserve the detail and composition of 50 for about two seconds. |
| 54 onward | Pillars become fewer, smoother and more abstract. Distant mountains, suns, depth and lighting remain convincing. | Preserve local stone structure. Reserve stronger stylization for a deliberate choice. |

### From one theme to the next

1. **Established theme.** Decide which features should persist, such as the wolf's fine fur.
2. **Transformation.** Invite a new composition. The largest frame change tells us when a transition is happening. It can be too early to pause.
3. **Stabilization.** Once the intended scene reads clearly, give the viewer time to see it. Continue camera motion while protecting the chosen composition and material detail. For the valley, start at frame 50 (12.5 s) and try about two seconds.
4. **Elaboration.** Now prompt for a specific change within that established scene. Try a vein of light spreading through fine stone cracks, then a path filling with reflective water. Independently try shifting pillar heights, moving the suns or evolving the colors. Keep the arch, layered stone, distant mountains and light recognizable until the next intentional transition.

The phases describe artistic intent. They have no effect on generation in 19.1 or 19.2. Track local detail separately from whole-frame scores, particularly when the background remains stable. A future test can reuse the saved frame 50 as its starter and spend the first eight source frames on stabilization. A fresh start resets feedback history, so this is a creative branch rather than a checkpoint continuation.

## Milestone 19.2 · Checking that measurement preserves output (#125)

We added a local, opt-in probe for selected source frames. It records the camera and upload, raw and visible generation, blend, correction stages and reference from a single pipeline step after checkpoint publication. With a simulated ComfyUI endpoint, both the standard and floating-point paths produced identical output PNGs and sampler sequences with and without capture.

We verified the original Crystal Valley frame 50 against the render receipt and used it as a new six-second Medium starter. The draft asks for two seconds of gentle stabilization followed by light spreading through cracks. A simulated replay with captures at new indices 0, 1 and 8 preserved all 24 output hashes. No actual FLUX inference was performed for this test. It verifies instrumentation only.

Frame 50 and frame 54 had close central-region fine texture scores (0.795 and 0.790), despite a visible loss of fine stone structure. Inspect the pillars separately from the horizon in a future live capture. The existing outputs cannot reconstruct the original raw FLUX returns.

## Milestone 19.1 · Testing texture peaks against owner picks (#125)

We verified 240 source PNGs across the two Low and two Medium wolf runs. The first mismatches were at #16 (4 s, Redux) and #48 (12 s, stronger valley cue). The [offline viewer](../frame-analysis.md) separates manually selected moments from suggestions based on local peaks in two texture bands.

In the revised Medium run the owner selected #0, #40 and #50. The first rule suggested #0, #34 and #40. The earlier Medium run produced the same suggestions despite its different ending. Frame 50 had stronger medium-scale detail than 51 (3.63 versus 3.41), while 51 had slightly more fine detail (0.82 versus 0.80). The largest camera-compensated change was at 48. That locates the transition, but the owner preferred a composition two frames later.

Keep this baseline as a diagnostic. A rule that locks onto the first texture peak could hold the wrong scene. Compare short windows after deliberate changes and test on other material before automating selection. The offline peak rule uses later frames, so a live controller would need buffering or a causal alternative.
