# Milestone 24 | From a two-minute loop to a second film

[Development journal](../development-journal.md) · [Current project context](../project-context.md)

[Opening](#milestone-24--build-the-hybrid-engine-through-a-two-minute-journey-139) · [Review](#243--see-the-destination-before-buying-motion-142) · [Easing](#245--can-the-engine-choose-its-own-easing-intervals-144) · [Production](#246--pay-for-a-shot-once-and-keep-the-route-back-145) · [Return](#247--find-the-reflected-landscape-and-return-to-the-opening-139) · [Archive](#milestone-2471--preserve-the-approved-edit-146) · [Second film](#milestone-2474--an-unrelated-film-from-discovery-to-final-review-146) · [Clean install](#milestone-2475--what-a-clean-hybrid-installation-needs-146)

## Milestone 24 | Build the hybrid engine through a two-minute journey (#139)

**Decision.** Extend the approved 32-second *Porcelain Passage* while turning its manual production steps into reusable engine behavior. The [design and creative arc](../hybrid-engine.md) carry us from the twin-sun valley through a living crystal forest, an organic civilization and the interior of an organism. Microscopic structures become cosmic, the camera pulls back to a planet, and the landscape resolves into the wolf's eye. The return tests whether we can aim for a specific destination and preserve movement across the loop.

**Why separate discovery from production.** Choosing the right image changed the result more than extending a weak transition. Let the artist or optional authoring agent describe scenes, references, prompts, camera direction, transitions, elaboration and musical cues. The engine should choose how to stage them, manage cost and preserve good work. Models supply imagery and motion. Package authoring guidance into a skill later. Avoid a mandatory paid language-model dependency.

**Review is a creative control.** Keep automatic picks available in an optional local browser reached from discovery or review. Let the artist scrub, compare, choose the frames to key on, save locally, reopen and revert. Review should end without animating anything. Preserve the high-level story separately from choices and the actual production record. Distinguish artist decisions from reusable rules by testing a second, unrelated story after the two-minute film.

### 24.1 | Capture the reference before changing the engine (#140)

The original selection file still described the discarded tunnel guide. The approved shot used five different guide positions. Capture the workflows and files that actually ran. The assembled movie also depended on temporary interpolation results that were no longer present. Recover them once and keep them in the cache. A reproducible production needs more than a seed and a storyboard.

The private bundle holds 520 assets including eight 97-frame archives, upstream discovery records for 44 recursive steps, the selected guides, workflows, motion map and 249 recovered samples. The [offline replay](../reference-production.md) used the first 96 frames of each shot and reconstructed both the assembly and the eased master byte for byte on the original Windows toolchain. The bundle contains no finished MP4. Linux verified all 520 files. Fresh diffusion and cross-platform encoding remain separate tests. No new cloud compute was needed.

### 24.2 | Drive the cached film from the storyboard (#141)

**What changed.** A story now carries the creative intent. A separate local production record pins the manifest, shot intents and manual guide choices. The archive remains authoritative for the prompts and images that actually ran. The [hybrid CLI](../hybrid-cli.md) can plan, resolve cached takes, print a review and render a matching complete cut, including a prefix of a longer plan. No automatic model fallback. The older bundle command still follows its existing renderer.

**The extra cue mattered.** The design sketch skipped the geode at 12 seconds. The approved production had a distinct shot for it. Keeping that cue makes the five-guide cavern and river handoff explicit. A transition can span several shots. The draft forest arrives at 44 seconds after a 12-second change beginning at 32, leaving four seconds to elaborate. Chapter timing after the valley is a draft for artist review.

**Verified.** The 32-second story and the first eight shots of the 120-second story resolve identically. Windows reproduced the opening from the short story. WSL reproduced it from the longer one using the matching Windows FFmpeg executable. Both assembly and final hashes matched the originals on both runs, without new inference. A full render stopped with 22 pending shots and created no output. The independently compiled example and 91 related tests passed. Discovery currently resolves existing choices. Generating new candidates and saving selections through a browser are 24.3 work.

### 24.3 | See the destination before buying motion (#142)

Discovery starts with the actual last frame of the approved take. It verifies the receipt and strips the vertical padding. A still can look the same in Windows and WSL and still have different PNG bytes, so the discovery identity uses decoded pixels and the shot intent. Individual files and their parents keep exact byte digests. We preserved the first experimental seeds and graphs when moving to this portable identity.

Local Z-Image Base takes one recursive step per candidate. A reference, when present, conditions only the first step. CPU CLIP checks whether each still is closer to the requested subject than the outgoing one and improves on the source. Whole-frame texture and distribution of edges supplement the center crop. The ranker caps the reward for departing from the old image so an unrelated picture cannot keep gaining simply by losing more of the original. An uncertain batch still offers a suggestion to inspect. Guide selection balances visual distance between successive images. Time placement is provisional, evenly spaced on the guide grid.

The CLI and browser use the same proposal and separate local choices. A stale selection is rejected before a save or a new plan. A boundary belongs to both shots. Review can run with ComfyUI stopped. A disposable browser test exercised scrubbing, wipe comparison, save, reread, preview and restore. The 80 targeted checks also covered interrupted collection, CLI-only review, stale inputs and the existing renderer.

The 32-44 second discovery test retains the 44-48 second interval for later elaboration. With the original transformation wording, six unreferenced 1792 x 1008 candidates produced sprigs on a mineral landscape. The engine proposed 1, 2 and 3, with low confidence. All six remained closer to the outgoing description. An artist might keep those early signs as intermediate material. They do not establish a living forest.

In a separate copy we described the view from inside the trees, with trunks in the foreground, roots on the bank and a canopy overhead. This matches the spatial lesson from the cavern. The same source and recipe produced four new stills. Changing the cue also changes its derived seeds, so this was a creative iteration, not an isolated prompt comparison. The automated pick is candidate 3. Its glass roots, twin suns and pink water give a convincing arrival. Candidate 4 has a more regular grove and may suit later elaboration. Candidate 2 bridges the valley and trees. With three steps through the selected destination, using two intermediate guides left no alternatives for that pair. This run tests destination choice much better than guide selection.

Candidate 3 improved the incoming similarity by 0.0287, but beat the valley description by only 0.0071 against the 0.0100 readiness threshold. Both descriptions share the same river and suns. Keep the uncertainty visible. A good ranking and a cautious readiness test can coexist. Gather more examples before tuning the threshold. Test motion between candidates 1 and 2 before judging the transition.

A separate copy of the first discovery survived selecting 1, 3, 5 in one process, resolving the changed boundary in another and restoring the automatic sequence in a third. All eight approved shots remained cached. Both trials were local. No video was generated, and the artist's preference is still pending.

### 24.4 | Let a discovery become an intermediate destination (#143)

The artist preferred the first run's crystalline landscape as a place to visit before the towering forest. The selector had already picked original candidate 3. Its low forest readiness was useful evidence about the final goal, but said little about the value of the landscape itself. The largest adjacent CLIP distance was 0.472 on that route and 0.534 on the direct forest route. This suggests a continuity test. It cannot predict whether LTX will grow a tree or dissolve between images.

Keep the artist's destination and timing constraints. When discovery finds a compelling, coherent step toward that goal, offer it as a place to settle. Let the scene live for a phrase through local motion and elaboration, then resume recursion from the established image. Compare the direct and staged routes. Look for shapes that can keep evolving, such as spires becoming trunks, and preserve spatial anchors like the river. Show the choice in review, let the artist decline it and ask before moving a fixed cue. Limit the search so a detour cannot silently consume the remaining time or budget.

In the proposed cut, use seconds 32-40 to enter the mineral landscape, 40-44 elaborate it, 44-52 grow the forest, 52-56 explore it. The original two-minute board stays intact. Test the second transition first with the selected still as a stand-in for the last elaborated frame. A production pass should check the actual handoff after elaboration.

**Matched local trial.** Starting at original landscape candidate 3, we replayed the four direct forest steps at 1792 x 1008. We verified the source pixels, recursive parent digests and each recorded ComfyUI graph. Prompts, seeds and settings matched the direct trial. The first step attached golden leaves to existing spires. Trunks followed the banks in step 2 and the canopy framed the suns in step 3. The largest adjacent CLIP distance fell from 0.534 to 0.494, still between steps 2 and 3. The initial landscape leg peaked at 0.472. Those distances do not include any future motion during elaboration.

The ranker chose steps 2, 3 and 4 with low confidence. Scores for 3 and 4 were nearly tied. Step 1 shows where the growth begins and may be worth retaining as a guide, even if it offers little semantic change. Compare 1-2-3 with 2-3-4 before spending on motion. This was a manually initiated branch and a local still test. Automatic stop selection, the elaboration handoff and motion remain to be tested.

**First motion test of the staged route.** The artist kept the first signs of growth, chose steps 1, 2 and 3 and settled on 3. The review CLI saved that override and retained the automatic 2, 3, 4 suggestion. A private adapter read the saved decisions, supplied motion prompts and moved the first guide of each eight-second transition to the shared four-second boundary. That last step is still manual. The artist should be able to review a proposed route, accept or edit its keys, save and invoke production from the same record. A CLI save and an open browser must agree on the current choices.

We added six four-second LTX shots at 1792 x 1008 and 24 fps. The actual generated endpoint of the landscape elaboration went into the next shot. The forest arrival held the river and both suns. At 37.2 and 38.6 seconds the valley-to-quartz generation jumped abruptly within one shot. The measured change in radial motion near 44 seconds was also pronounced. Intermediate discovery stills alone do not guarantee smooth motion. Keep the raw take and inspect adjacent frames as well as clip boundaries.

A second local cut uses short RIFE interpolations across the two jumps and optical-flow-based easing across the flight into the forest. The interpolated crystals briefly soften. Both 56-second cuts preserved every decoded frame of the approved 32-second opening. Each joined file matched its two source portions over 1,344 frames. We used one L40S at a time, with six first-attempt successes, 588.428 generation seconds, 817.07 total sandbox seconds and a sampled peak of 42,392 MiB. Await artist review before choosing the next branch.

### 24.4.1 A | Can a softer middle guide keep the camera moving? (#143)

For the 36-40 second quartz shot we halved only the frame-32 guide strength, from 0.70 to 0.35 in the first pass and 1.00 to 0.50 in the second. Verified all three source image hashes and graph equality after reversing the two edits. The original and new take use the same image build, prompts, seeds, timing and endpoint strengths. One L40S run produced 97 verified frames in 102.255 seconds of generation, 142.33 seconds sandbox elapsed. No paid retry.

Compared both takes without smoothing in matched eight-second exports. The first jump at 37.17 seconds disappears. The banks continue outward and the camera passes the frame-32 guide in continuous motion. The share of adjacent frame pairs with median tracked displacement below 0.25 pixels dropped from 93% to 28%. At 38.50 seconds the composition resets sharply. Both suns become small and close together, the camera appears to pull back and the last second nearly freezes. Only 4% of tracks survived the consistency check at the reset, so the peak is an indication of discontinuity and cannot be read as a reliable camera speed.

A softer guide gave the model freedom to keep moving in this trial. It did not ensure a continuous route to the selected arrival. Preserve the opening and downstream shots. Test perspective-compatible guides against this result, including the placement and apparent size of distant landmarks. Inspect the end of the move and its handoff alongside overall motion. Keep the experiment separate from the selected film.

### 24.4.1 B and C | Make the destination agree with the camera (#143)

The artist liked the glide and cloud of dust in A before its reset. We used the moving view at A frame 32 as the new intermediate guide. A forward/backward tracking check between frames 44 and 54 supplied a coarse field of image motion before the pullback. The first projection stretched a sun. For the selected branch we fit one similarity transform over distant features, blended it into the measured field near the edges and advanced the view in two steps. Local Z-Image Base rediscovered surface detail and luminous quartz after each step. The arrival prompt retained the mineral dust. This two-dimensional approximation used prior footage and manually selected frames. Automatic first-pass discovery remains to be tested.

Both new shots kept the start, LTX prompt, seeds, timing, image build and endpoint strengths. B reused the original workflow and C reused A's weaker middle guide. Only the two new guide images differed within each matched pair. One L40S at a time, both first attempts successful. B used 102.709 generation seconds and 146.82 sandbox seconds. C used 97.469 and 138.57. Verified all 97 frames per shot. Kept 96 for each four-second comparison.

| Raw take | Guide images | Middle strengths | Nearly still steps | Longest forward streak |
| --- | --- | --- | ---: | ---: |
| Original | Initial | 0.70 / 1.00 | 88 | 1 |
| A | Initial | 0.35 / 0.50 | 27 | 58 |
| B | Based on A's glide | 0.70 / 1.00 | 0 | 95 |
| C | Based on A's glide | 0.35 / 0.50 | 0 | 95 |

Each clip has 95 adjacent frame pairs. Nearly still means median tracked displacement below 0.25 pixels. Forward means median outward flow above 0.5 pixels with at least 35 percent reliable tracks. These measurements describe apparent image motion. Subject motion also affects them. B and C maintained forward motion through the previous reset. C had a steadier pace, stronger dust and less apparent doubling around the suns. Changing the two guide images together also changed content. The experiment does not isolate which image mattered most.

A local cadence test preserved even frames and both ends of C, using RIFE to estimate the 47 intervening odd frames. Mean absolute difference in consecutive paired radial steps dropped from 2.09 to 0.22 pixels. An edge statistic was comparable, but individual textures may still change. Compare against raw C before adopting this treatment.

The original continuation still starts at the old destination. Mean absolute grayscale difference across that join rose from about 0.92 to 18.22 on a 0-255 scale for C. The new take should branch into a new continuation from its actual endpoint. Keep the artist's approved film and the old branch intact. Both experiments are private previews. No change to production defaults.

### 24.4.1 | Carry C's arrival through the living forest (#143)

The artist preferred C. We kept the first 40 seconds, then made four new four-second LTX shots. Each started from the actual final image of the preceding shot. After following the river bend, we estimated motion near the end of the shot and made three new local Z-Image guides using the earlier forest prompts and seeds. A lighter intermediate guide left room to travel between the developing trunks. The last shot explored the forest without a prescribed endpoint.

A matching image does not guarantee a matching pace. The pink river continued through the join, but the forest rushed past at 48 seconds and then almost froze. A local timing pass spread the fast part over nearly six seconds, borrowing time from the slower approach and the pause. We chose the timing intervals by hand, used tracked motion to distribute the travel within them and used RIFE for fractional frames. Both cuts retain the same opening and closing duration.

| Measured over the new 16 seconds | Original timing | Eased timing |
| --- | ---: | ---: |
| Steps below 0.25 pixels of tracked movement | 28 | 0 |
| Peak median movement in pixels per frame | 32.66 | 17.07 |
| Largest change in speed between steps | 26.32 | 4.67 |

These are image measurements. Changing branches, occlusion and reflections can affect them. Inspect the fast pass between the trunks around 50-51 seconds for softness and the visibility of the suns. The engine should consider how fast imagery is already moving on both sides of a join when allocating time. This remains an editorial experiment.

Both private cuts verified at 1,344 frames, 24 fps and 1792 x 1008 with the same first 960 decoded frames. Four sequential L40S runs took 514.85 seconds of sandbox time including 389.042 seconds of generation. No paid retries or deployment changes.

### 24.4.2 | Separate destination readiness from the decision to visit (#143)

The artist accepted the eased forest cut, including the crystal growth around 45 seconds. Softness during the fast pass read as motion blur. The test for the new director was whether it could explain a useful stop without treating that stop as the final destination.

On the saved six-candidate discovery the director proposed candidate 3. It had positive progress toward the cue, better combined detail and composition than the source and a similar broad layout. On an isolated copy we accepted the stop, reopened the plan, restored the original choices and checked the eight cached shots. This is a retrospective check on the material that informed the rules. The original 44-second cue leaves room to visit at 36 seconds and resume discovery at 40. It does not reproduce the longer approved edit.

A single motion fit rejected the moving river because near and distant surfaces advanced at different speeds. A fallback measures agreement on radial direction across the image. About 78% of reliable river tracks agreed. The still canopy correctly used the exact view, while the closing forest supported a small projection. Only the first discovery input moves. The shot endpoint remains unchanged.

A separate bar-based forest-to-civilization brief produced approach, change, arrival and elaboration directions offline. The visual transfer test remains open, along with automatic finishing and connecting discovery to subsequent animation. No paid generation in this check.

### 24.5 | Can the engine choose its own easing intervals? (#144)

We measured the original 56-second C cut at 24 fps. The only editorial constraint was to preserve the approved first 40 seconds. The director's shot labels, manually chosen timing map and finished benchmark were excluded from the automatic timing calculation. The test is retrospective on footage that informed the approach.

The detector found the slowdown at 44 seconds, surge at 48, stall at 50.83 and restart at 52. It grouped those changes into one 42-54 second edit. The planner integrates visible travel, smooths the speed target and looks up fractional source frames at equal cumulative distances. The smoothing width grows with the severity of a change. The original guide frames remain available in the source footage.

| Final 16 seconds | Original | Manual | Automatic |
| --- | ---: | ---: | ---: |
| Near-still steps below 0.25 pixels | 28 | 0 | 0 |
| Peak median travel, pixels per frame | 32.66 | 17.07 | 18.26 |
| Largest step in speed, pixels per frame | 26.32 | 4.67 | 5.28 |

The automatic edit stays in the rapid approach about half a second longer. At 52 seconds the manual cut is already clear and the automatic image still carries motion blur. The speeds are tracked image displacements, including moving subjects. A lower peak alone cannot establish artistic preference.

The Linux CLI and Windows planner agreed on all 1,344 source positions. For a fair comparison, the local assembly harness sampled the same native PNG archives with the same RIFE model and encoder as the manual film, and reused the original 960-frame prefix. Decoded hashes of the opening matched for all three cuts, including the geode, river and valley. A separate 120 BPM plan pinned eleven landmarks without frame drift. The video CLI also passed a short end-to-end check using local RIFE. No paid generation took place. Temporal conditioning across LTX shots remains a separate experiment.

### 24.5 | Carry motion across the join with a short LTX video guide (#144)

The artist approved automatic finishing on the 56-second film. To test motion before finishing, we revisited the 44-second river-to-crystal-growth join. The baseline fed LTX the terminal image. The experiment fed the preceding eight frames plus the same terminal image as one nine-frame video guide to both passes. We increased the internal sequence from 97 to 105 frames, then removed the eight overlapping images after decode. The original four-second duration, prompt, guide strengths, final image and seed values stayed fixed. Different latent dimensions change the noise realization. This is one paired observation without easing.

| Measurement | Single image | Nine-frame history |
| --- | ---: | ---: |
| Incoming / outgoing motion in pixels per frame | 3.44 / 0.99 | 3.44 / 3.62 |
| First second of new shot | 1.11 | 3.29 |
| Last second of new shot | 0.63 | 0.06 |
| Near-still steps in new shot | 1 | 43 |
| Generation seconds on one L40S | 97.94 | 103.40 |
| Sandbox seconds | 125.67 | 136.14 |
| Highest sampled GPU memory in MiB | 42,080 | 42,691 |

Motion is the median tracked displacement. The join uses eight steps on either side, excluding the boundary step. The new shot carried the river's forward travel very well. It then slowed, moved again and became nearly still from 46.5 seconds. At that time mean absolute grayscale error against the destination was already 4.08 compared with 10.22 for the control on a 0-255 scale. This is consistent with early arrival at the visual target. It does not establish why LTX slowed.

Keep the approved film and the single-image default. Test whether a moving shot with a free ending can make better use of video history before adopting it. Judge the full shot as well as the seam, and keep automatic finishing available. The one new run used cached weights, ephemeral private inputs, a 900-second cap and no paid retry.

### 24.5 | Give the transformation priority over constant camera speed (#144)

The artist preferred the one-frame handoff. Crystal branches appeared to grow out of existing forms. In the nine-frame take, some of them faded into view even though the speed across the join was nearly continuous.

**Structural continuity** means that a viewer can follow how a shape becomes the next one. **Camera continuity** means that movement through the space feels intentional. A change in speed or direction can be part of the journey when the camera eases into and out of it. Matching speed at a join is only one diagnostic. It cannot establish whether the transformation is convincing.

Preserve the single-image handoff for transformations and use the automatic timing pass to ease changes in pace. Timing can redistribute existing motion. It cannot turn a dissolve into growth. Reserve video history for future trials exploring an established scene. This was one comparison with a fixed destination, so the mechanism behind the fading remains uncertain.

### 24.6 | Pay for a shot once and keep the route back (#145)

A destination guide expresses intent. The frame LTX actually delivers starts the next shot. The CLI now checks those pixels, the selected guides, workflow, seeds and model inventory before reusing a take. The preview includes downstream shots in its estimate until it knows their real starting images. A different seed leaves the earlier take intact. Every verified shot gets a cut snapshot so later reviews can change without losing the old edit.

Reserve work locally before submission. Modal gets a unique name and a durable private volume for each shot so a lost client can retrieve the frames. Start new jobs only with an explicit shot allowance. Reconnection can collect work and stops before any new submission. Keep the volume until local verification, then remove that shot’s volume manually when it is no longer needed. This trades a little storage for protection from paying twice.

**Rehearsal.** Carried the first 40 seconds of the original C cut through unchanged and used the four archived forest sequences as stand-ins for provider output. All input images matched the earlier guide pixels. The new director’s wording and some intermediate weights differed from the manual workflows. The experiment tests the handoff and editing path. It makes no claim about reproducing new model samples. Reassembling the saved cut matched all 1,344 decoded frames of the original 56-second film before motion finishing. A second preview needed zero new shots. Changing the seed at 48 seconds kept 48 seconds and left only the final four seconds dependent on the new arrival.

**Evidence and next step.** All 510 tests passed, including simulated loss of a submission reply and an interrupted download. A read-only check confirmed the Modal app and model inventory. No live generation or uploaded inputs. Test live recovery and measure cost on the next chapter, from the crystalline forest toward an organic civilization, after reviewing the route with the artist.

### 24.6 | Can the artist still recognize the forest inside the city? (#145)

The first production trial used the forest’s actual final frame and the approved 56-second film. The author described a city grown out of the trees, an eight-second transformation along the river, and four seconds of life in the city. Standard discovery generated six recursive stills with no manually supplied guides. The automatic route chose 1, 2, 3 and 4. A braided root becomes a footbridge. Repeated lit windows and layers of balconies emerge around the trunks. The later two proposals leave a wider opening toward the light.

Candidate 4 scored highest but still matched the forest description slightly better than the city description. The uncertainty is worth showing the artist. A successful hybrid scene may have strong evidence for both subjects. Keep the choices inspectable and wait for the artist’s read before changing how we score them. Stills cannot tell us whether the bridge will appear to grow in motion.

**Reproducibility.** Windows and Linux returned almost identical camera estimates, but the tiny difference changed the first projected image’s hash. The CLI now saves and verifies that input with the local discovery files. Windows collected the frames and WSL ranked the same six images. No repeat generation. The true endpoint still starts the animation. All 511 tests passed. Keyframe approval and live animation remain open.

### 24.6 | Live recovery and the difference between a still camera and a still scene (#145)

The artist approved the automatic city route without overrides. The CLI used three sequential Modal L40S jobs. Each animation used the verified last frame of its predecessor. Worker times were 129.64, 124.08 and 104.31 seconds, excluding startup and transfers. The WSL credential expired during the third job. After sign-in, resume retrieved the existing archive, checked all 97 frame hashes and completed assembly with zero new submissions. The overnight gap was client downtime. It does not belong in the compute estimate.

The 68-second assembly preserved every decoded frame of the 56-second opening. Automatic finishing then eased the 54–58 second interval in a separate cut. The 64-second preview had felt jerky to the artist. The original frames confirmed abrupt changes on different sides of the picture at 58.5 and 58.8 seconds. A near-static camera at 60–64 seconds triggered the sustained-rest rule even while the tower shapes were changing. The first two guided shots alternated small and large frame differences. The third had much more even pacing. This does not yet isolate which workflow detail caused the pattern.

**Local comparison only.** Retain the automatic camera timing, reconstruct the uneven steps between even frames with RIFE, bridge two clusters of sudden changes and ease the start of the last shot. The largest adjacent-frame mean absolute grayscale difference in the first shot fell from 9.22 to 4.40 on a 0–255 scale. At 60–64 seconds the mean absolute change in that difference fell from 0.923 to 0.110. The extra interpolation can briefly soften or double edges. A smoother measurement is not artistic approval. Both 68-second cuts verified at 1,632 frames. Keep structural timing experimental pending comparison.

### 24.6.1 | Can we direct the change between the selected images? (#147)

The artist still saw dissolves and abrupt changes after local interpolation. Follow an edge as the scene transforms. Can we watch one root become part of a bridge? Can a tree grow terraces without a completed tower blinking into view? Camera speed can vary if it eases into the new movement.

**Division of work.** The author or a future skill can inspect the selected frames and offer one physical description. For this trial I added “Roots on opposite banks reach over the water and braid into a footbridge as the trunks spiral outward into inhabited terraces, each amber window opening in the bark.” The engine decides when and how strongly to guide the animation. Keep the description optional, preserve discovery and avoid a required captioning call.

**What changed.** The director spaced the four intervals at 64, 32, 32 and 64 frames across both jobs, replacing the repeated 56 and 40. For these images it halved intermediate strengths to 0.35 and 0.50. The same four selections, target images, endpoint strengths and seeds were used. The second job began with the first job’s actual final frame. Prompt, timing and strength changed together, so this comparison cannot isolate their effects.

**Before easing.** At 56–60 seconds an arch reaches out from the right bank and takes root across the river. The largest two steps fell from 17.42% to 8.54% of total adjacent grayscale change, although small and large steps alternate more strongly. At 60–64 seconds the largest two steps rose from 5.96% to 10.34%, with a visible jump around 61.5 seconds. Camera movement nearly stops across the handoff. A convincing bridge can coexist with uneven motion. Check both shots with the artist and try another scene before adopting this timing broadly.

**Cost and recovery.** 516 tests passed before the trial. Two sequential L40S workers ran for 109.12 and 112.51 seconds, excluding startup and transfer. No retries or third shot. Verified all 1,536 decoded frames against the approved opening and new chapter. The next CLI preview reused both jobs with zero submissions. A single eight-second job would require 193 frames instead of 97. Evaluate memory separately given the roughly 42 GB sampled in earlier four-second forest runs.

### 24.6.1 | Can the camera carry us across the change? (#147)

The artist accepted the revised forest-to-city transformation as the working reference. The environment reshapes more convincingly. A stationary view may draw attention to the uneven changes that remain. Let the camera change speed gently and respect an intentional pause.

The storyboard already asked for a glide along the river. The production handoff can project the first discovery input, but the later stills do not enforce that travel. Across the forest approach, median radial movement was roughly 1.8 pixels per frame. At 56 seconds it began alternating between almost zero and 1.1. By 58 seconds even the moving steps had nearly disappeared. Retiming alone has little to work with.

**Isolate camera motion.** Keep all 288 frames of seconds 52–64 on their existing beats. Use a centered crop to fill in missing forward travel as the pace eases toward one quarter of the incoming speed over three seconds. Spread a maximum 1.18× enlargement across the whole transition. At 60 seconds median tracked movement on either side went from 0.045 and 0.071 to 0.426 and 0.436 pixels per frame. The bridge stays in view. The outer towers lose some framing. This comparison tests perception only. The structural steps are still in the source, and the crop cannot reveal new space.

**For generalization.** Give selected guides a common direction of travel before animation. Preserve the actual starting pixels, anticipate where the camera should be at each guide and check the next real endpoint. Avoid resetting the framing or accumulating a crop between shots. Compare with another scene and an intentional rest. The study stays separate from production pending review.

### 24.6.1 | Carry the approved glide from a city into a living chamber (#147, #139)

The artist preferred the continuous push. Even slight magnification helps the eye follow the river while the world changes around it. Preserve that movement when the artist wants to travel, and allow intentional pauses. The hybrid finish command now offers `--glide` for a chapter with an attached opening. It measures the incoming push, fills missing forward movement with one bounded crop across the entire chapter and refuses a sustained pullback. Real perspective and newly visible surfaces still depend on generation.

**The frame that matters is just beyond the edit.** The last displayed frame is 95. The next chapter starts from frame 96. Reframe the actual endpoint using the terminal scale, save matching frames 84 and 94 for motion estimation, and pair the handoff with the finished movie. The full 64-second export retained all 1,344 opening frames and matched the reviewed magnification curve exactly. The average absolute channel difference across the cut fell from 22.48 with the wider image to 3.69 with the reframed endpoint. All 1,536 frames checked. The next discovery recognized coherent forward travel and projected only its first input.

**Discovery at 64–80 seconds.** Use eight seconds to travel beneath a bridge into a luminous organism and eight to explore. Six local Z-Image candidates followed the rose current into a ribbed chamber. CPU CLIP selected 1, 2 and 3. Candidate 5 had the highest measured detail, but missed the subject margin threshold (0.0074 versus 0.0100). Its amber cells and open passage make it worth reviewing as a later destination. Keep the automatic route until the artist chooses. The browser shows film and chapter times. All 524 tests passed. No animation submitted for this chapter.

### 24.6.1 | Under the bridge and into the organism (#147)

The artist chose 1 → 2 → 3 → 5. The two transformation shots used guide frames 64 and 32 relative to their respective starts. Both shots landed on their chosen endpoints. Two more shots explored the chamber from the actual preceding frames. Verified the inputs against the four selected PNGs and each received endpoint. The bridge passes close overhead before the camera banks into the ivory ribs. The teal opening and branching filaments emerge as foreground tissue crosses the lens. Review the speed of that turn with the artist.

**When foreground motion obscures the view.** The radial tracking estimate briefly reversed under the arch while almost all tracked points were lost. A centered crop should stay fixed there. During a gap lasting at most one second the hybrid glide now holds its magnification if the scene is moving rapidly and three reliable forward steps bracket each side. Longer gaps, ambiguous travel and sustained pullbacks still stop the pass. The original measurements remain in the report. Across 25 low-confidence steps the crop held exactly. The 16-second chapter required only 1.020× terminal magnification, with no additional zoom over the final four seconds.

**Production.** The first local preflight lacked the tested image setting and stopped before submission. Restored the image from the previous production records. Four sequential L40S jobs used 433.94 total worker seconds, estimated at $0.26–$0.30 for worker time alone, excluding startup, storage and transfer. No paid retries. The 80-second assembly passed frame count and timestamp checks. All 526 tests passed. Creative review pending.

### 24.7 | When ribs become spiral arms (#139)

The artist approved the entire 80-second cut, including the quick turn under the arch and the pace of the arrival. Keep the actual movement as a reference. A measured speed change can help a journey feel physical.

For the next local discovery, follow the bent ivory ribs into stellar arcs, the amber cells into stars and the teal vessels into nebular filaments. Preserve the diagonal foreground branch as a dust lane. The engine detected forward travel at the handoff and projected the first discovery input about 6% closer. The verified source remained fixed.

Six recursive Z-Image stills passed the subject check. The automatic route chose 1, 2, 3, 4 and 5 at 82⅓, 84, 85, 86 and 88 seconds. Candidate 3 retains more texture and deeper teal. Candidate 5 opens up the starfield and scores slightly higher overall. The close spacing in the middle is automatic. Check in motion whether the later guides help or constrain travel. Reserve 88–96 seconds for exploration before the planetary pullback. Artist review pending. No manual selection or animation submission.

### 24.7 | From the organism to the spiral nursery (#139)

The artist approved the automatic picks without changes. The chamber’s central opening became a spiral, and a foreground branch kept its position as it took on the appearance of a dark dust lane. During exploration the camera passes that lane, leaving the amber core and a much wider field of stars. Watch the change of speed at 88 seconds as this move begins.

**Camera tracking.** A texture change at 82.7 seconds weakened one tracking sample between two reliably tracked, nearly stationary views. The chapter glide now estimates only that camera step from its neighbors, preserving the raw diagnostics and every frame’s time. Uncertain cuts, long gaps and pullbacks still require review. The correction reached about 1.17× by 88 seconds and finished at 1.18×. The camera slowed less abruptly at the entrance. The acceleration into the dust lane remains visible.

**Verification.** The four sequential L40S jobs used 409.17 worker seconds with no retries. Estimated compute for that time was $0.25–$0.28 before startup, storage and transfer. Verified every selected image, the four handoffs and all 2,304 decoded frames against the 1,920-frame approved opening and 384-frame chapter. All 528 tests passed. The 96-second film and matching endpoint remain private for artist review.

### 24.7 | Look for alternating frame changes before changing the guides (#139)

The artist liked the cosmic imagery but noticed jerky changes at 81–83 seconds. The first four seconds use the same two-stage LTX-2.3 video model as the later shots. Z-Image provided discovery stills. The first two shots have additional guides, while the last two animate from the preceding endpoint alone. A Z-Image still is a conditioning input. The video runs at 24 fps throughout.

**Check adjacent changes in the source.** Downsample each unpadded raw image to 672 × 378 grayscale. Within seconds one to three of each shot, compare the mean absolute pixel change for even and odd destination frames. The ratio was 6.20 for the first cosmic shot and 1.12 for the second. The revised city shots measured 7.68 and 5.17. Both organism transitions were near 1.00, as were the wolf and cavern transformations. The smooth organism and first cosmic shot used the same intermediate guide strengths and the same number of guides in their first four seconds. The pattern precedes finishing, but this does not isolate a cause in LTX.

**Offline diagnostic, no production changes.** Look for repeated pairs of unusually unequal steps in either phase. A single heuristic flagged both revised city shots and the first cosmic shot, leaving the other nine tested shots alone. Rebuild the intermediate images at those steps with local RIFE. A second option also spreads abrupt changes over neighboring frames within the same pair of pinned guides. The maximum shift was about four frames. Reapply the existing glide. On the finished 81–83 second excerpt the peak grayscale difference went from 10.46 to 5.91 with interpolation alone or 4.93 with pacing. Preserve an artist comparison since texture can soften, motion can double, and interpolation cannot invent a missing structural transformation. The sample set is small and the thresholds are experimental.

### 24.7 | Transformation continuity across the 96-second film (#139)

The artist approved the local cosmic smoothing comparison. The hybrid CLI now offers `finish --continuity` after camera finishing. It looks for repeated alternating small and large steps in either phase. It can detect a pattern across a guide but cannot move that guide. This distinction mattered in the first rehearsal. Resetting detection at every guide missed two uneven steps immediately before one of them.

Use the original take before magnification when a verified cut is available. Preserve shot boundaries, guide images at their scheduled times, the camera curve, explicit timing constraints and the actual frame for the next chapter. RIFE rebuilds uneven steps from retained neighbors. A local change-based timing adjustment inside each guide interval leaves room for the transformation to develop. It stays within a quarter second of the original time. The preview reports decisions before interpolation. The pass is optional because an artist might want a stepped effect, and interpolated detail can soften.

**First full pass.** All 24 shots were screened, with no scene-specific overrides. Three received smoothing. The two city shots at 56–64 seconds and the first cosmic shot at 80–84 seconds contained 31, 21 and 26 weak steps respectively. Peak adjacent grayscale change dropped from 5.82 to 3.84, 4.77 to 3.15 and 10.46 to 4.93 on 672 × 378 measurements. The cosmic timing matched the approved study, and the sampled grayscale frames matched exactly. Treat these as timing diagnostics and review the imagery separately.

All 2,304 frames verified at 24 fps. Decoded frames through 56 seconds and from 64 to 80 seconds matched the original exactly. The last 12 seconds retained their timing but shared an encoding pass with the cosmic repair. Verified the unchanged endpoint and motion samples against the original and linked them to the new movie. All 538 tests passed. No new generation or paid jobs. Artist review of the full sequence remains open.

### 24.7 | Carry the galactic core through a planetary pullback (#139)

The artist confirmed that the forest-to-city transformation was much smoother in the 96-second continuity pass. For the next 16 seconds we started discovery from its verified endpoint with forward projection disabled because the camera changes direction. The board asks for the amber core to remain visible as a sun while the surrounding spiral opens into a planetary landscape.

Local Z-Image discovery produced six candidates. Automatic selection put guides 1 and 2 at 100 and 101⅓ seconds and destination 3 at 104 seconds, leaving eight seconds to explore. The amber light stays near the same horizontal position as a cloud bank becomes a ridge. Candidate 4 shows a clearer planetary curve even though the selector preferred 3. A still can show that the landmark survived. Whether the tilted horizon in 2 levels gracefully and the camera feels like it is pulling back must be judged in motion. The artist approved the automatic selection.

**112-second production trial.** Four sequential L40S shots used 484.4 worker seconds in total, with no paid retries. The second shot included candidate 2 as a soft guide at frame 32, with stage strengths of 0.35 and 0.50. In the generated shot a luminous blue ring opens onto the landscape around 100 to 103 seconds. The result reads as moving through a portal. Retaining a landmark and reaching a destination do not by themselves establish that a shot followed the requested pullback.

For this reversal we skipped the forward glide and finished the new chapter separately. The three timed guides stayed fixed. Automatic easing interpolated 139 frames around speed changes near 108 and 110 seconds. The continuity pass found no repeated uneven cadence in these four eased shots. A timing correction cannot change the portal into a different spatial transition. The final 1792 x 1008 film verified at 2,688 frames at 24 fps, including exact matches for all 2,304 decoded opening frames and all 384 finished chapter frames. The artist liked the portal and approved continuing from this chapter.

### 24.7 | Find the reflected landscape and return to the opening (#139)

Use discovery for the eye and a fixed image for the loop. Six recursive Z-Image candidates started from the verified 112-second endpoint without forward projection. Automatic selection placed 1 at 114 seconds, 2 at 114 and two thirds and 3 at 116. The next four seconds target the decoded first frame of the actual film. Both shots passed offline planning. No animation has been submitted for this return.

The eye appears above the sun in 1. In 2 and 3 the skyline and reflection are visible inside the iris. Candidate 3 cleared the margin over the previous scene (0.033) but its gain against the destination prompt was only 0.0101, below the 0.015 threshold. The prompt describes the landscape as part of the eye. Reusing content intentionally may reduce the measured gain. Check this on more examples before changing the threshold. The artist chose 1, 2 and 5 to preserve the reflection and gain a more distinct pupil.

**Two-minute loop trial.** The two sequential L40S shots took 257.8 worker seconds in total with no paid retries. A second sun briefly appears around 113 seconds as the reflection comes into view. The iris retains the mountain skyline as the camera pulls back toward the first portrait. Automatic easing interpolated 75 frames in the last shot. The continuity detector found no repeated uneven steps inside either shot.

**Check the playback boundary separately.** The fixed opening target at 120 seconds is outside the displayed frame range. Measure the step from displayed frame 2879 to frame zero. The standard edit showed a larger step there than on either side. For a separate local loop export we kept chapter frame 184, used RIFE to interpolate the final seven frames toward the actual opening with t = x(1.45 - 0.45x) for x = 1/8 through 7/8, and excluded the duplicate endpoint. Mean absolute grayscale change at the wrap fell from 7.31 to 5.05 on 672 x 378 samples. This extra finish was specific to the trial. The engine does not yet perform this wrap check automatically.

Verified 2,880 frames at 24 fps and 1792 x 1008. All 2,688 decoded opening frames match the approved 112-second film exactly. A short replay runs from 110 seconds through the wrap and the first blink. Artist evaluation remains open.

## Milestone 24.7.5 | What a clean hybrid installation needs (#146)

An import-only check with the old deployment disabled exposed a dependency in the LTX cost preview. The preview got its rates and worker configuration through the recursive renderer. The two workers happened to request the same resources. We separated the cost calculation so each renderer supplies its own profile. Changing the legacy deployment can no longer silently change an LTX estimate.

A temporary source subset passed 127 offline tests without the FLUX renderer, deployment tree, model weights or provider credentials. These tests use simulated providers and the existing Python environment. The full checkout passed 584 offline tests including legacy behavior. The next milestone still needs live validation on clean installations.

All three installed Z-Image discovery files matched the published Comfy-Org files. The autoencoder also matches the older FLUX inventory. Matching bytes gives us a candidate source for independent provisioning. It cannot establish where a copy came from or which rights apply. See [integration readiness](../hybrid-readiness.md) for evidence, the setup split and release checks.

## Milestone 24.7.4 | An unrelated film from discovery to final review (#146)

The artist approved the finished 76-second film and chose to move toward release. The new subject and composition exercised all four transition types. It took several storyboard revisions and review stops. We reused verified takes as the story grew. This was an artist-directed production on an existing installation. We still need a clean installation trial.

| Interval | What we kept | What we learned |
| --- | --- | --- |
| 0–20 s | A breathing organism and a garden emerging from its ribs | The first, photorealistic thread concept gave little motion beyond a loose strand even after prompt and strength changes. Changing the starter and story was an artistic choice. On the new board, describing how the existing ribs unfold helped the garden feel attached. |
| 20–36 s | An inward journey to a cathedral | The compressed reveal looked like a cut. Giving the same four guides full shots worked better. Timing, conditioning and the execution environment all changed. |
| 36–56 s | A morph into planetary orbits, then a four-second elaboration | The artist liked the mix of realism and surrealism, particularly after 41 seconds. One foreground sweep at 48 seconds helped the impression of depth. Earlier sweeps were less convincing. Avoid treating every occlusion as a defect. |
| 56–76 s | A pullback into a translucent bell and a quiet final approach | None of the six candidates passed both readiness checks. The artist replaced the suggested destination 4 with 6, keeping guides 1 → 2 → 3. The planets became legible inside the bell even though the view stayed closer and the final pulse was subtler than planned. The artist accepted that interpretation. |

The CLI reused all 18 prior takes for the final shot. The selected cut contains five local ComfyUI shots and 14 Modal L40S shots. The latter recorded 1,456 worker seconds, about $0.89–$0.99 at the estimator’s rates. This is a compute estimate for the selected cloud takes only. It excludes other attempts, local work, storage and transfer. A local LTX attempt ended in a Windows restart after driver errors. We continued animation on Modal, kept Z-Image discovery local and ranked on CPU. We recovered one interrupted cloud download without paying for a duplicate shot.

Automatic finishing kept the guide times and retimed 464 frames. Neither a supplemental forward glide nor separate cadence repair triggered. Around the 72-second cue the ratio of measured outward speeds fell from 3.80 to 1.45. The 60- and 64-second joins still changed speed noticeably. Both the assembly and finished film verified at 1,824 frames, 24 fps and 1792 × 1008. Keep the private media, prompts and receipts outside Git.

The lesson for release is to keep the artist’s choice visible and reversible, especially when the automatic destination is uncertain. The optional stop versus direct comparison on a matched interval remains untested. This run did not establish cloud discovery, parity on a clean machine or commercial licensing.

## Milestone 24.7.4 | Room for a transformation (#146)

New hybrid productions work back from each arrival. The defaults allow three shots for gradual evolution and four for a morph or change of viewpoint. These are creative starting points from the garden and cathedral trials. The director leaves room for a preceding elaboration when possible. Fixed durations, bar cues and saved production timing stay under the artist’s control.

On longer transitions the selector now limits automatic guide count to the available shots. This gives important images full endpoint conditioning. Short sequences retain the clustered rhythm that worked in the wolf trial. Artist overrides can still add intermediate images. A versioned production record keeps prior implicit timing and guide choices reproducible.

For the orrery we folded the pulse into the transformation and started with a pixel match to the approved 36-second cathedral frame. Local Z-Image generated six stills. CPU CLIP selected 1 → 2 → 3 → 4 at 40, 44, 48 and 52 seconds, one endpoint per shot. The red arches curl into orbits around the same sun. Candidate 4 retains a tilted ring at lower right that disappears in 5 and 6. The scores for 3 through 5 were close. Check the actual image before asking for motion tied to a detail like a split ring. The artist accepted the automatic selection. The four rendered shots retained the structure of the arches as the planets emerged.

All 581 offline tests passed. Windows collection needed an extended path for the nested discovery directory. The [cloud discovery plan](../hybrid-engine.md#proposed-modal-discovery) keeps generation separate from ranking, review and video spending.

## Milestone 24.7.4 | Giving the cathedral reveal a full shot (#146)

We reused the five opening takes, the same stills in order (1 → 3 → 4 → 5), the storyboard transformation and the seed. Extending the transition from eight to sixteen seconds let each guide become a four-second shot endpoint. The change from 1 to 3 had four seconds instead of 1.33. The cathedral appeared through moving stems around 24–25.5 seconds. We saw no repeat of the one-frame cut. The camera still accelerated early and settled for much of the remaining shot. A foreground object briefly obscured the view near 33 seconds.

This is evidence for allowing more time at difficult reveals. We also changed guide strength by using endpoints, the director generated different per-shot instructions, and execution moved from local ComfyUI to Modal. The trial does not isolate timing or establish a universal duration. Preserve musical cues when budgeting time for the next journey.

Four sequential L40S jobs returned 97 frames each. We reconnected to the third job after a network interruption without resubmitting it. Modal reported $0.2781 in compute excluding storage and transfer. We verified all four source handoffs, destinations, seeds and the 864-frame export at 24 fps. The comparison plays both transitions at normal speed before any finishing.

## Milestone 24.7.4 | A jump inside the cathedral transition (#146)

We kept the automatic route 1 → 3 → 4 → 5 after artist review. The engine used the actual ending of the revised garden. Three local LTX shots took 198, 190 and 153 seconds. The 32-second export passed timing and decode checks for all 768 frames. We verified the guides, the source pixels at each handoff and the submitted prompts.

The change from frame 61 to 62 of the first new shot looked like a cut at 22.58 seconds. It was present in the raw output two frames before the intermediate guide at frame 64. The next shot also used a half-strength intermediate guide and had no comparable jump. Timing alone does not establish the cause. Review the raw frames near the guides as well as the joins. The final shot followed the filament toward the sphere. Successive arches lighting up were harder to distinguish.

Elaboration text also informs still discovery. To keep the approved selections and strengths we rendered through the arrival at 28 seconds, then used the CLI chapter handoff and film prefix for the revised elaboration. We compared the directions against the full editable board. Only the 28–32 second shot changed. A future authoring workflow could let artists retain reviewed guides explicitly when revising motion after arrival.

## Milestone 24.7.4 | A shared guide between two shots (#146)

The first three-shot transition after an eight-second opening exposed a path bug during preview. The guide at the end of one shot also starts the next. Both shots held the same dictionary, so converting each guide path from the discovery folder to the project folder added the directory twice. Each shot now gets its own record for the same image. The regression test covers preview and production after a completed opening.

The local run reused both opening takes and kept the automatic selection of 1, 3 and 6. We verified each new shot's starting pixels against the preceding endpoint and its destination against the selected still. Three local ComfyUI runs took 213, 207 and 223 seconds. The assembled cut has 480 frames at 24 fps. The inputs, settings and output stay private.

The largest change in the raw cut came half a second after the 12-second join. Petals moved across the lens, followed by little movement from about 13.5 to 16 seconds. Another foreground bloom crossed the view in the final shot. The artist found the falling flowers comical and the pause distracting.

The selected stills showed one existing form developing into a canopy. The motion note asked for many individual blooms. This mismatch could explain the foreground objects. The pause may have a separate cause. An authoring agent can check the selected images and describe what stays attached and what keeps moving. An offline preview of that one-field edit retained the opening, all discoveries and the three guide times. It changed only the three transition directions. The local rerun reused the opening and guides 1 → 3 → 6. Only the positive prompt changed in each submitted workflow, with seeds held fixed. Each later shot inherited the new ending of the previous shot. We verified the three handoffs and all 480 frames at 24 fps.

The bell folded around the existing ribs and the final shot kept the passage clear. A red rim still swept close to the lens around 13 seconds. The near-pause shortened from roughly 13.5–16 seconds to 14.5–16 seconds. Describing how the existing form unfolds helped with the detached flowers. It did not fully resolve pacing. The artist preferred the revised cut and kept its 20-second ending for the next discovery. We added the [motion prompt comparison](../authoring/creative-principles.md#write-motion-from-the-selected-stills) to the authoring guide.

Keep the transfer trial within the controls available to artists. Preserve the baseline and record interventions. Judge release readiness by whether the documented workflow works on new material, including revision and reuse. Leave creative refinements that need custom processing for later. The later cathedral and orrery trials built on this ending.

## Milestone 24.7.3 | Keep the arrival on time while easing the approach (#146)

We rebuilt the two-minute film from the 30 archived takes and used the approved edit as a comparison. The [finishing command](../hybrid-cli.md) reads scene directions and measures movement across the assembled film. A forward push that briefly stalls can borrow a small zoom if subsequent motion can absorb it. Three joins at 64, 80 and 96 seconds needed a different treatment. The next take already started closer because discovery had used a cropped frame. Matching that framing gradually removed the jump. An artist can protect a deliberate pause or disable the zoom.

The first automatic pass preserved the cavern arrival at 12 seconds but left a sharp change in speed, from 1.7 to 9.9 pixels per frame. Keeping a cue fixed still allows the frames on each side to move in time. Easing both sides toward a speed they could share brought those medians to 5.1 and 6.4 over the adjacent eight frames. The approved edit measured 5.4 and 6.9. We regenerated the 105-frame section locally with RIFE and verified that the other 2,775 decoded frames were identical to the first pass.

The plan preserved all 12 scene cues and picked the same three shots for transformation smoothing that we had treated by hand, starting at 56, 60 and 80 seconds. The loop adjustment affected the final seven frames. The mean absolute grayscale change into frame zero at 672 × 378 fell from 7.33 to 4.13, compared with 5.05 in the approved film. That measures a smaller jump. The artist approved the automatic edit after watching the comparison. During review we also checked that a sideways glide would leave the framing alone. This test reused one production. Transfer to unrelated footage remains open.

## Milestone 24.7.2 | Let each shot establish the next scene (#146)

The storyboard fixes when we want to arrive. Only the completed shot tells us where the camera actually is. The [production command](../hybrid-cli.md#produce-a-complete-storyboard) now waits for that image before generating the next set of candidates. It also handles the case where the artist chooses an intermediate stop and wants to continue toward the original destination after elaboration. The same saved choices work in automatic production and browser review.

An edit to a camera movement or transformation can affect later scenes. Preserve previous takes and look at what the next search actually uses. For new continuations we compare the incoming endpoint, the two earlier frames used to estimate movement, and the relevant scene instructions. An animation-only note can reuse stills. If the resulting view changes, the next search follows the new view. The engine keeps earlier choices available when an artist reverts an edit.

We combined the chapter boards into one private two-minute story, including the quartz landscape before the forest and the eye before the final portrait. We pinned the last destination to the approved opening frame. In a temporary rehearsal, simulated Z-Image, CLIP and LTX results drove the real planner, guide scheduling, checkpointing, frame verification and FFmpeg assembly. The first invocation stopped after 14 shots at 56 seconds. The next completed the remaining 16 and assembled 2,880 frames. Editing only the last transformation reused the other 29 shots and all 66 candidates across 11 discoveries.

This checks the production sequence and revision behavior. The approved film remains the artistic reference. Live generation, whole-film finishing and transfer to a new story still need their own evaluation.

## Milestone 24.7.1 | Preserve the approved edit (#146)

We rebuilt the 120-second *Porcelain Passage* loop from 30 selected shots without using a finished movie as input. The private kit contains 1,688 inventoried assets. Each four-second shot supplies 96 displayed frames and an extra endpoint for handoff. A fresh restore matched the approved file byte for byte. A [separate check](../reference-production.md#compare-a-complete-film) confirmed all 2,880 decoded frames and their timing at 24 fps and 1792 × 1008.

**The encoder order mattered.** An all-Windows replay matched the first 56 seconds and diverged at the city. The city, organism and cosmic shots had first been encoded with Ubuntu FFmpeg 6.1.1, then processed on Windows with OpenCV 5.1.0 and FFmpeg 9.1. Restoring that order matched every saved intermediate digest. We recovered 465 temporary interpolation samples once with local RIFE 4.6 and cached them alongside the surviving samples. Replay now needs no model. The separate last-seven-frame interpolation toward the actual opening frame reduced the grayscale jump into the blink from 7.31 to 5.05 at 672 × 378. Keep that decision distinct from smoothing within a shot.

| Seconds | Artist and engine decisions | Selected worker seconds |
| --- | --- | ---: |
| 0–8 | Keep the blink, clustered wolf guides and detailed bloom. | 223 |
| 8–16 | Use five cavern guides so the crystals emerge during the approach. | 218 |
| 16–32 | Follow the river and ease the arrival at the twin suns. | 402 |
| 32–56 | Continue from the moving arrival and preserve the crystal growth. | 716 |
| 56–64 | Keep automatic city selections, forward glide and both cadence repairs. | 222 |
| 64–80 | Use the artist’s 1 → 2 → 3 → 5 route into the organism. | 434 |
| 80–96 | Keep automatic cosmic selections and repair the first transformation. | 409 |
| 96–112 | Accept the unexpected portal on the automatic route to the planet. | 484 |
| 112–120 | Choose 1 → 2 → 5, target the opening portrait and adjust the wrap. | 258 |

The chapter records pair visual review and manual interventions with motion, brightness and fine texture. This silent cut had time cues in seconds. No musical beat alignment was recorded. Selected workers ran for about 56 minutes 7 seconds in total, an estimated $2.07–$2.28 using the historical L40S, CPU and memory assumptions. This excludes discarded takes, retries, local work, storage and transfer. The logged intervals add up to about 69 minutes 45 seconds but switch from runner time to client time after shot 14. Total production time, artist hours and actual charges are unknown.

The next test is whether one editable board can coordinate a new production, honor saved choices and resume after an edit. An exact replay establishes the reference for that test.
