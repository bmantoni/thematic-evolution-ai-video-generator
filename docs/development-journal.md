# Development journal

## Milestone 26.6 | Packaging the tested engine (#157)

The [two-minute film](https://youtu.be/X_WO8QgdEOU) and the four-second deployment check serve different purposes. The first shows the creative result. The second identifies the exact animation candidate we verified. We checked the public video page signed out and paired it with the editable board and starter.

The v2 release mapping resolved to the rehearsed candidate from a clean WSL client. Reconstructing the build context from the ZIP lets us update the client and guides after rehearsal while catching changes to model inputs, image dependencies, animation code or the preview itself. Keep the tag target and ZIP checksum together when publishing. Changing the Git commit changes the archive identity even if the files are the same.

## Milestone 26.5 | Checking a candidate from an empty client (#157)

The [validation record](hybrid-readiness.md#265-candidate-validation) separates the parts that ran on real models from the ones we simulated. An isolated Ubuntu client needed no legacy renderer to plan or exercise the production flow. The new WSL matcher reproduced the saved scores and keyframe choices on both searches. Repeating the timing analysis gave the same source pairs. Compare frame selection and interpolation within numerical tolerance when verifying an edit across installations.

We reused the existing LTX volume. The candidate image took 108 seconds to build and 61 seconds to rehearse, including full weight hashes. In the live preview the wolf blinked and turned toward the viewer. The four seconds took 107.3 worker seconds. The 97th image belongs to the next shot. Checking both the four-second movie and the entire source archive from a second connection confirmed that distinction without starting another job.

The GPU preview established that the staged image can animate a starter. It did not reproduce the directed wolf-to-fractal opening, which needs the discovery and review steps. Keep the public demonstration separate from the deployment check.

## Milestone 26.4 | Releasing the animation worker (#157)

The [deployment workflows](hybrid-deployment.md) follow the split we used to make both films. Discovery and frame selection happen locally. Only LTX needs a persistent GPU-ready environment on Modal. The old research volume already contains the three files in the right order. Check its receipt and sizes before downloading anything, then verify the content hashes during CPU rehearsal. Keep the compiler and Python header probe in the image build because the first LTX experiment failed when Triton needed to compile a kernel.

The hybrid release ID binds the worker, workflows, image and model inventory. A candidate gets an ID before anyone changes the default. The CLI accepts a specific ID so an artist can keep using it across editing sessions. A GitHub preview records its resolved selection before launching one sandbox. The image carries the public wolf starter, prompt and preview implementation so an older release can still run its own check.

We tested the lifecycle with simulated provider responses. A local rehearsal packaged the public starter and used a repeated still in place of inference. Real FFmpeg produced and decoded exactly 96 frames at 1792 × 1008 and 24 fps, and the receipt hash matched. Live image construction, the six-minute CPU check of the mounted weights and the L40S preview still need separate validation. The v1 registry and its default are independent.

## Milestone 26.3 | What a model checksum can tell us (#157)

The [hybrid inventory](../tools/hybrid/models.json) now describes the files used for each stage. Keep the wire format for LTX stable. Reordering the same three models would give the worker a new volume name and make saved shots look stale. License notes and changes to discovery should never invalidate an approved animation on their own.

We checked the six large local weights, three CPU matcher files, eleven optional reference files and two RIFE files with `./visualizer models`. The [source review](hybrid-models.md#sources-and-terms) found a byte-identical autoencoder in both the Z-Image export and Black Forest Labs’ Schnell distribution. That gives us a reproducible source without changing the artwork. We cannot reconstruct where the historical copy came from. Preserve download origins during provisioning. Resolve the Gemma export and interpolation weight terms before offering a hosted product.

The working setup split CPU ranking and Modal across two Python environments. A combined requirements file makes the normal client easier to install while keeping ComfyUI separate. Offline dependency resolution used the existing environments. A clean install and a live deployment still belong to 26.5.

## Milestone 26.2 | Separating the engine without losing work (#157)

The main migration risk was making a saved film look like a new production. The client identifies a take by the model inventory, generated workflow, source and guide pixels. We preserved those inputs and the saved director versions while grouping [the engine components](hybrid-readiness.md#ownership-and-dependencies). We kept the original v1 entry point because deployment inventories and local bundle commands use its exact path.

For the two public hybrid boards, the plan, review JSON, preview and calculated shot identities matched the pre-move baseline at `9143162`. The identity comparison covered production versions 1, 2 and 3. The v1 engine, runner and scene package bytes and the release input files also matched.

A second rehearsal used the pre-move CLI with simulated image and video providers to save four shots and two reviewed transitions. In a temporary source tree without the v1 renderer or research commands, the new CLI retained the choices, estimated zero new jobs and rebuilt the same 16-second MP4 byte for byte. FFmpeg ran locally. This checked compatibility in the existing Python environment. A fresh machine and live candidate still need validation under 26.5.

## Milestone 26.1 | Decide on stills before paying for motion (#157)

The 76-second transfer film used five local LTX shots and fourteen Modal shots. Local animation worked, but a later attempt coincided with driver errors and a Windows restart. The artist can make most of the important decisions on stills. In the last journey, changing the destination from candidate 4 to 6 was a meaningful creative choice before animation. Local Z-Image discovery and CPU ranking let the artist make that decision without spending on a cloud shot.

For v2, recommend local discovery and optional review, Modal LTX animation and local finishing. Later searches depend on the actual endpoint of an earlier shot. Budget and review in stages. A plain production preview estimates Modal compute offline. Execution still requires an explicit provider, execution flag and positive per-command shot limit.

The [public Porcelain Passage board](../samples/porcelain-passage.json) uses the existing wolf portrait and describes the porcelain relief in words. We checked the original 30 shot boundaries, behaviors and scene assignments against the private board. Explicit transition lengths retain its timing under the newer defaults. The original reference, artist decisions and fixed return frame stay private. The [release checklist](release-example.md) pairs future demos with their editable inputs.

A clean source ZIP previewed the full 30 shots and the opening alone without a provider request. In a separate offline rehearsal, simulated stills and animation exercised the first three shots. The coordinator reused the four-second opening and paused for review at 8 and 12 seconds. These checks cover the workflow. The public adaptation has yet to be rendered with live models.

## Milestone 24.7.5 | What a clean hybrid installation needs (#146)

An import-only check with the old deployment disabled exposed a dependency in the LTX cost preview. The preview got its rates and worker configuration through the recursive renderer. The two workers happened to request the same resources. We separated the cost calculation so each renderer supplies its own profile. Changing the legacy deployment can no longer silently change an LTX estimate.

A temporary source subset passed 127 offline tests without the FLUX renderer, deployment tree, model weights or provider credentials. These tests use simulated providers and the existing Python environment. The full checkout passed 584 offline tests including legacy behavior. The next milestone still needs live validation on clean installations.

All three installed Z-Image discovery files matched the published Comfy-Org files. The autoencoder also matches the older FLUX inventory. Matching bytes gives us a candidate source for independent provisioning. It cannot establish where a copy came from or which rights apply. See [integration readiness](hybrid-readiness.md) for evidence, the setup split and release checks.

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

All 581 offline tests passed. Windows collection needed an extended path for the nested discovery directory. The [cloud discovery plan](hybrid-engine.md#proposed-modal-discovery) keeps generation separate from ranking, review and video spending.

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

The bell folded around the existing ribs and the final shot kept the passage clear. A red rim still swept close to the lens around 13 seconds. The near-pause shortened from roughly 13.5–16 seconds to 14.5–16 seconds. Describing how the existing form unfolds helped with the detached flowers. It did not fully resolve pacing. The artist preferred the revised cut and kept its 20-second ending for the next discovery. We added the [motion prompt comparison](authoring/creative-principles.md#write-motion-from-the-selected-stills) to the authoring guide.

Keep the transfer trial within the controls available to artists. Preserve the baseline and record interventions. Judge release readiness by whether the documented workflow works on new material, including revision and reuse. Leave creative refinements that need custom processing for later. The later cathedral and orrery trials built on this ending.

## Milestone 24.7.3 | Keep the arrival on time while easing the approach (#146)

We rebuilt the two-minute film from the 30 archived takes and used the approved edit as a comparison. The [finishing command](hybrid-cli.md) reads scene directions and measures movement across the assembled film. A forward push that briefly stalls can borrow a small zoom if subsequent motion can absorb it. Three joins at 64, 80 and 96 seconds needed a different treatment. The next take already started closer because discovery had used a cropped frame. Matching that framing gradually removed the jump. An artist can protect a deliberate pause or disable the zoom.

The first automatic pass preserved the cavern arrival at 12 seconds but left a sharp change in speed, from 1.7 to 9.9 pixels per frame. Keeping a cue fixed still allows the frames on each side to move in time. Easing both sides toward a speed they could share brought those medians to 5.1 and 6.4 over the adjacent eight frames. The approved edit measured 5.4 and 6.9. We regenerated the 105-frame section locally with RIFE and verified that the other 2,775 decoded frames were identical to the first pass.

The plan preserved all 12 scene cues and picked the same three shots for transformation smoothing that we had treated by hand, starting at 56, 60 and 80 seconds. The loop adjustment affected the final seven frames. The mean absolute grayscale change into frame zero at 672 × 378 fell from 7.33 to 4.13, compared with 5.05 in the approved film. That measures a smaller jump. The artist approved the automatic edit after watching the comparison. During review we also checked that a sideways glide would leave the framing alone. This test reused one production. Transfer to unrelated footage remains open.

## Milestone 24.7.2 | Let each shot establish the next scene (#146)

The storyboard fixes when we want to arrive. Only the completed shot tells us where the camera actually is. The [production command](hybrid-cli.md#produce-a-complete-storyboard) now waits for that image before generating the next set of candidates. It also handles the case where the artist chooses an intermediate stop and wants to continue toward the original destination after elaboration. The same saved choices work in automatic production and browser review.

An edit to a camera movement or transformation can affect later scenes. Preserve previous takes and look at what the next search actually uses. For new continuations we compare the incoming endpoint, the two earlier frames used to estimate movement, and the relevant scene instructions. An animation-only note can reuse stills. If the resulting view changes, the next search follows the new view. The engine keeps earlier choices available when an artist reverts an edit.

We combined the chapter boards into one private two-minute story, including the quartz landscape before the forest and the eye before the final portrait. We pinned the last destination to the approved opening frame. In a temporary rehearsal, simulated Z-Image, CLIP and LTX results drove the real planner, guide scheduling, checkpointing, frame verification and FFmpeg assembly. The first invocation stopped after 14 shots at 56 seconds. The next completed the remaining 16 and assembled 2,880 frames. Editing only the last transformation reused the other 29 shots and all 66 candidates across 11 discoveries.

This checks the production sequence and revision behavior. The approved film remains the artistic reference. Live generation, whole-film finishing and transfer to a new story still need their own evaluation.

## Milestone 24.7.1 | Preserve the approved edit (#146)

We rebuilt the 120-second *Porcelain Passage* loop from 30 selected shots without using a finished movie as input. The private kit contains 1,688 inventoried assets. Each four-second shot supplies 96 displayed frames and an extra endpoint for handoff. A fresh restore matched the approved file byte for byte. A [separate check](reference-production.md#compare-a-complete-film) confirmed all 2,880 decoded frames and their timing at 24 fps and 1792 × 1008.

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

## Milestone 25 | Carry creative decisions across sessions (#148)

The artist approved the return to the wolf. We agreed to keep creative interpretation with the artist and optional authoring agent. The engine owns reproducible execution and spending enforcement. The [creative guide](authoring/creative-principles.md) records the process, including when the artist preferred the unexpected portal and when a deliberate reflection made an automatic recommendation uncertain.

Keep the same operations usable from the CLI and a future application. Evaluate a skill for guidance and a thin MCP adapter for tool access. A local process and a hosted service should be able to refer to the same kinds of project, revision and job records. A dropped connection must not authorize another charge. These are design goals for [#148](https://github.com/bmantoni/thematic-evolution-ai-video-generator/issues/148). No skill, MCP service or billing system has been implemented in this documentation pass.

## Milestone 24 | Build the hybrid engine through a two-minute journey (#139)

**Decision.** Extend the approved 32-second *Porcelain Passage* while turning its manual production steps into reusable engine behavior. The [design and creative arc](hybrid-engine.md) carry us from the twin-sun valley through a living crystal forest, an organic civilization and the interior of an organism. Microscopic structures become cosmic, the camera pulls back to a planet, and the landscape resolves into the wolf's eye. The return tests whether we can aim for a specific destination and preserve movement across the loop.

**Why separate discovery from production.** Choosing the right image changed the result more than extending a weak transition. Let the artist or optional authoring agent describe scenes, references, prompts, camera direction, transitions, elaboration and musical cues. The engine should choose how to stage them, manage cost and preserve good work. Models supply imagery and motion. Package authoring guidance into a skill later. Avoid a mandatory paid language-model dependency.

**Review is a creative control.** Keep automatic picks available in an optional local browser reached from discovery or review. Let the artist scrub, compare, choose the frames to key on, save locally, reopen and revert. Review should end without animating anything. Preserve the high-level story separately from choices and the actual production record. Distinguish artist decisions from reusable rules by testing a second, unrelated story after the two-minute film.

### 24.1 | Capture the reference before changing the engine (#140)

The original selection file still described the discarded tunnel guide. The approved shot used five different guide positions. Capture the workflows and files that actually ran. The assembled movie also depended on temporary interpolation results that were no longer present. Recover them once and keep them in the cache. A reproducible production needs more than a seed and a storyboard.

The private bundle holds 520 assets including eight 97-frame archives, upstream discovery records for 44 recursive steps, the selected guides, workflows, motion map and 249 recovered samples. The [offline replay](reference-production.md) used the first 96 frames of each shot and reconstructed both the assembly and the eased master byte for byte on the original Windows toolchain. The bundle contains no finished MP4. Linux verified all 520 files. Fresh diffusion and cross-platform encoding remain separate tests. No new cloud compute was needed.

### 24.2 | Drive the cached film from the storyboard (#141)

**What changed.** A story now carries the creative intent. A separate local production record pins the manifest, shot intents and manual guide choices. The archive remains authoritative for the prompts and images that actually ran. The [hybrid CLI](hybrid-cli.md) can plan, resolve cached takes, print a review and render a matching complete cut, including a prefix of a longer plan. No automatic model fallback. The older bundle command still follows its existing renderer.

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

## Milestone 23.4.9c | Choose a transformation by what the viewer should experience (#138)

**Creative direction.** The artist liked the early view of the twin suns in the proposed guides. The harder question is whether the engine can repeat the effect with different artwork. Treat the following as working hypotheses for the planner and authoring agent. They are not new required storyboard fields or a set of implemented modes.

| Behavior | What the viewer sees | Approach to test |
| --- | --- | --- |
| Morph | A wolf's features become a porcelain fractal in place. | Generate forward from the source. Select recursive intermediates that preserve recognizable contours and use more guides near the change. |
| Journey inward | A new world comes into view inside an existing detail. | Work backward from the destination. Place it at a progressively smaller scale within the source, protect distant landmarks, and regenerate the connecting surfaces. |
| Journey outward | The camera pulls back to reveal a much larger setting. | Outpaint beyond the established view in stages, retaining the subject as a spatial reference while the surroundings emerge. |
| Elaboration | Water flows and light travels across an established scene. | Let video diffusion animate the scene with sparse guides. Carry motion across shots and check the approach to the next cue. |
| Evolution | The same forest passes from winter to summer. | Keep the composition and change its material, lighting or state progressively with intermediate prompts and images. |

**Scope of the evidence.** The crystal study used a hand-picked opening, scale, masks, prompts and denoise strengths. It tests whether the sequence of guides can direct a continuous approach. It does not establish automatic focal-point selection or transfer to unrelated subjects. If the approach works, try another image pair with a different composition before investing in a general planner. Let the artist describe the intended change and keep model-specific controls optional.

**Controlled four-second trial.** Replaced the single tunnel guide at frame 56 with the three approved views at 24, 48 and 72 in both LTX passes. The original start and end guides, prompt, seeds, sampler and pacing were unchanged. One L40S run, 97.2 seconds generation and 126.7 seconds sandbox elapsed, no paid retry. Verified 97 raw frames and used the first 96 for a separate 32-second assembly. No easing was applied. Only 12-16 seconds use new source frames.

**Observation before artist review.** The landscape appears early through the small opening and stays visible as it grows. The original spike in the 14.5-14.75 s quarter-second window is gone. Median measured outward motion there fell from about 32 to 1.4 source pixels per frame, with unreliable tracking on some original frames. The largest adjacent mean pixel change across the shot and joins fell from 22.1 to 15.1, but the change at the 16 s join increased from 7.6 to 14.8. Review the slowdown as the rim clears and the pickup into the river flight. The timing, count and content of the intermediate guides changed together. This test cannot isolate their individual contributions.

**Combined local cut.** The artist preferred the revised cavern. Remeasured the 32-second revision and applied the same first-pass settings used in 23.4.9a to 10.5-16 and 23-28 seconds, with 0.68 s smoothing. Local RIFE interpolated 249 frames. In the quarter seconds before and after the 12 s join, median outward motion changed from 1.6 then 9.7 pixels/frame to 5.5 then 6.5. At 14.75-15 s the slowdown eased from 1.1 to 2.5 pixels/frame. The valley settles at 26.54 s instead of 25.71 s, keeping the soft part of the arrival on screen longer. Verified both 768-frame exports and the unchanged input hash. This combines the two experiments without another paid render. Artist review pending.

## Milestone 23.4.9b | Building the view through the geode (#138)

**Artist feedback.** Easing noticeably improved the zoom. The abrupt replacement of the tunnel still warranted a test with different guide images.

**Local study.** Keep the 12 s geode and 16 s cavern. Generate intermediate views from both endpoints. Use a crop of the geode for the near field and place a smaller view of the destination at the vanishing point with a feathered mask. Protect the sky and mountains in latent space while Z-Image Base redraws the surrounding geology. Make the 14 s arch first, use that result inside a wider geode crop for 13 s, and increase the destination's coverage for 15 s. This was a manually designed ComfyUI study with three 1792 x 1008 generations, 443.4 seconds of local inference in total. Verified image and graph hashes against the receipts.

**Review question.** At 13 s the fluted flower is still visible and the copper glints already connect to the river. Both suns are visible too. The middle view retains a soft mineral rim. By 15 s cobalt ribs reach the edges. This gives the landscape a continuous position across the stills but brings it into view earlier. The effect on motion and the timing of the reveal remain untested. No Modal run.

## Milestone 23.4.9a | Measuring and easing camera motion offline (#138)

**Why.** The artist liked the crystals falling during the approach and the living river beneath the arch. Forward motion jumped at 12 s, the rock peeled away around 14.8 s, and the approach to the valley stopped too quickly. Adjacent pixel changes at the joins had missed the velocity discontinuity. One similar frame at the cut tells us little about the motion on either side.

**Experiment.** The [offline motion study](hybrid-sequence.md#compare-camera-timing-offline) tracks radial motion and maps a smoothed cumulative distance back to source frames. The two editorial windows were 10.5-16 s and 23-28 s. Timing within each was automatic. RIFE 4.6 interpolated 250 fractional positions locally. No new diffusion or Modal work. Rechecked the resulting full-size film and synchronized comparison at 768 frames, 24 fps. The comparison uses a fresh measurement of the encoded result.

**Results.** Median outward motion in the quarter seconds either side of 12 s changed from 1.6 then 12.6 pixels per frame to 6.6 then 8.0. The valley settled around 26.54 s instead of 25.71 s. The first pass keeps more time in motion but stretches some existing blur. A second mapping focused on 14-16 s lowered the measured flow spike while visibly dropping the remaining rock rim faster. The largest adjacent mean pixel change around the reveal rose from 22.3 to 27.4 at quarter resolution. Prefer the first pass for review. Low tracking confidence and occlusion call for direct inspection. Retiming alone cannot make the walls develop into crystals. Test intermediate artwork next, pending artist review.

## Milestone 23.4.8 | Porcelain Passage, a canonical 32-second sequence (#138)

**Creative direction.** Prioritize one complete work built around the approved 23.4.6b blink and fractal transformation. Leave legacy-board compatibility out of this effort. The older abstract test frames are useful diagnostic evidence, but they do not define the level of depth and realism we want. Revisit recognition and adaptive discovery when an actual shot in the new piece needs them.

**Architecture.** The [experimental sequence planner](hybrid-sequence.md) treats a scene cue as its arrival. It assigns the preceding four seconds to the transformation and intermediate shots to elaboration. The storyboard supplies visual directions. A private selection file binds saved takes and image guides to time boundaries. The tested LTX graph templates and paid dispatch remain in the private lab. Guide timing, package preparation and storyboard compilation live in reusable modules. This is a four-second-grid experiment, with artist-selected keyframes and sequential handoffs.

**Offline rehearsal.** Rechecked the approved opening's 194 source images and recreated its eight-second assembly in temporary storage. Generated four 1792 x 1008 stills locally with Z-Image Base. A crop of G43 yielded a geode. A deeper view through its center revealed a thread of light leading through a tunnel. An independently composed cavern used the successful arch, winding river and twin suns. Reframing that landscape opened a wider valley view, still framed by blue rock on both sides. The compiled 768-frame plan passed the offline package checks, using placeholder endpoint data for size checks only where animation has not yet been rendered. No new Modal work at this checkpoint.

**Live trial.** Porcelain Passage reused the approved 23.4.6b opening and added six four-second shots on one L40S at a time. All six finished on the first attempt. Generation took 516.4 seconds in total, with 657.9 seconds of combined sandbox elapsed time and a sampled peak of 42,420 MiB. Each shot supplied 96 displayed frames from a 97-frame render. The extra endpoint from each open-ended river shot became the next shot's starting guide. We checked all 768 decoded frames of the silent 32-second, 1792 x 1008, 24 fps master against the corresponding cropped sources.

**Where to look.** The bloom's amber hollow becomes a tunnel and its glowing stream becomes the river beneath the twin suns. The strongest changes occurred inside two shots, near 14.8 seconds as the cavern opens and 25.4 seconds as the valley briefly softens and resolves. All seven joins had mean absolute pixel changes close to their local medians. This checks for abrupt jumps but cannot establish perceived continuity. Review the speed of those reveals separately from the joins. Selection remained artist-directed. The automated part was scheduling and carrying the chosen imagery through the sequence.

## Milestone 23.4.7 | Shortlist arrivals across different scenes (#138)

**Reference choice.** The artist preferred 23.4.6b. In the longer eye transition of D the background felt artificial. Preserve the brisk transformation and the room to breathe on either side. The guides in B were chosen by hand from the recursive path. The relative gaps were 4, 2, 1, 2 and 3 blocks of eight playback frames. The opening allowed the blink, the tightest interval carried the biggest change, and the gaps widened toward arrival. Use this as an initial timing profile, independent of which images are selected. These experiments do not prove a universal alignment rule or an optimal duration.

**First offline comparison.** Tested the [guide planner](keyframe-planning.md) on 98 existing images in eight hand-bounded windows with short descriptions and recorded camera cues. Six were outside the wolf transformation. The earlier one-pass hold detector chose an anchor in two windows. The new offline proposal can see the whole window, including late arrivals. It identified two consecutive destination matches in five windows and flagged three for review. The checks have different goals and these counts are not accuracy measurements.

Ceramic panels to desert and the luminous seed entering a void had readable destinations. The missing crystal chamber, ambiguous branching and stylized forest illustrate why the artist needs to see what the matcher saw. The desert options remain visually similar. The artist's F43 and G41 both appeared among three candidates, neither ranked first. Even with G41 pinned the automatic route kept 38 and omitted 40, unlike the manual path. Embedding distance alone can privilege a dramatic detour over continuity. Review silhouettes, backgrounds and motion across neighboring frames before trusting automatic choices. Look beyond this one reference for the next creative trial.

Verified 90 possible arrival plans, exported private review choices and checked six-guide timing against B. No new image or video generation, deployment or default change.
### Storyboard replay | Does the selected route tell the intended story?

The artist defines the scene, what should survive the change and the musical cue. The engine should recognize the destination and propose the visual route. Recognition is an estimate and a failed check does not authorize changing the scene. The hybrid workflow remains experimental.

Replayed 117 saved images at six prompt changes. Used the exact outgoing and incoming prompts from the archived plans, checked them against the authored bar or seconds cue, and stopped before the next prompt. Discovery windows were selected for review. Playback placement was the four-second research profile. No video was generated. Only the seed in the void passed the two-frame match. The other top-ranked frames are proposals for inspection. With the same shorter window, replacing a short description with the full prompt turned both the desert and lattice from suggestions into review cases. Even the short desert prompt from the actual board was within the token limit. Prompt length alone cannot explain this.

Compared automatic intermediate frames with evenly spaced discovery samples, fixing endpoints and count. In five routes with intermediate images, the worst distance from any source frame along the route to its nearest selected example was lower with automatic selection, using both CLIP distance and mean absolute RGB difference on 64 x 36 thumbnails. Coverage is not evidence of smooth motion. The sixth, spiral, ranked its first generated frame highest and had no bridge. In all six windows the largest consecutive camera-compensated luma change was in the first step. No selector can recover a missing in-between composition from those saved frames.

The desert preserved the diagonal panel edges and pale monoliths but offered near-duplicate arrivals. The seed-to-lattice transition retained porous intermediates before the segmented ribs emerged. The sprouting seed developed cyan threads, with little sign of the requested dense architecture. Evaluate distinguishing features in the authored prompt separately from persistent subject descriptions. Flag an unbridged jump before spending on animation and explore a gentler generation step there. Keep the user's scene and its timing intact.

## Milestone 23.4.6 | Discover the compositions, then animate the journey (#138)

**Artistic decision.** The artist singled out G41. Specular reflections tracing the curled ridges made the material feel real. F43 also works as living coral. We have enough control to compose a sequence. Skip H and leave the subtler depth effect for later. Neither branch establishes a universally better model.

**Separate two clocks.** Recursive generation discovers images. A discovery step can be useful even if the audience never sees it. A keyframe pairs a selected composition with an intended time in the finished piece. Frame 41 can arrive four seconds into a new take regardless of its position in the source render. The hypothesis is that we can explore aggressively, keep surprising results, and let a video model supply continuous motion without having to show every intermediate state. A risk is losing some of the recursive path's visual logic or its fine texture.

**Selection and keyframing.** Start with the artist choosing anchors. Evaluate the lifecycle's readiness and detail signals against G41, F43 and weaker neighbors. A bright highlight or sharp texture by itself says little about whether a scene has arrived. Look for recognizable new structure with depth and an action worth following. Offer distinct candidates for review before trusting automatic choices. Keep a selected image, source, settings and timing together. Allow a pin or replacement and rebuild only the clips touching a changed anchor. An interesting early discovery need not move a musical cue.

**First connected trial.** Start with the wolf at 35, turn its near eye into G41's amber rosette, then open that rosette into the fluted bloom at G43. The last image is an existing continuation through G42. The four seconds after arrival test whether the material can evolve while retaining its identity. Use the same middle guide for both LTX shots. A shared guide does not guarantee matching decoded frames or velocity. Compare both decoded endpoints to G41, inspect the actual cut at normal speed and frame by frame, and watch for specular flicker, a pause, a restart or a sudden sharpening. Check the raw join before trying blends or deliberate camera moves.

**Goal.** In 23.4.7 evaluate selection and timing. In 23.4.8 drive discovery, release, selection and animation from existing scene descriptions, optional references, transition and elaboration prompts, and seconds or bars. Keep lower-level controls inside the engine. In 23.4.9 judge an entire 20-30 second piece with several transformations, internal motion, an exploratory camera move and musical landmarks. Measure creative control, continuity, cost and revision time. Keep the existing FLUX renderer available throughout.

**Offline prototype.** Verified source hashes for 35, G41 and G43 and the G41 to G42 to G43 chain. Prepared two copies of the tested two-stage workflow with new motion prompts. The middle guide matches byte for byte after reflecting eight rows on each edge for the 1792 x 1024 model input. An RGB marker test decoded 96 samples per clip in order for 192 frames at 24 fps, with the cut exactly at four seconds. Keep each 97th sample for inspection. The viewer and join tests are offline. Artist review, binding the new input manifests to the private worker and a separate live decision remain. Motion and seam quality are unknown.

**Connected trial, awaiting artist review.** The artist chose G43. Ran two isolated L40S sandboxes sequentially against the persistent weights with no paid retries. Generation took 90.879 and 89.082 seconds. Sampled peak GPU use reached 42,114 and 41,982 MiB. Verified 97 PNGs per shot, kept both endpoints for inspection and joined the first 96 frames of each with no blend. The resulting 1792 x 1008 MP4 decoded to exactly 192 frames at 24 fps.

The wolf blinked. The new surface appeared partly as a dissolve. The rosette and highlights matched closely across the cut. Motion slowed before the join and accelerated afterward as the rosette opened. Mean absolute 8-bit RGB change at the cut was 4.21 versus medians of 1.85 and 7.54 over twelve steps before and after. Image agreement and motion continuity deserve separate checks. Both raw clips showed a brief drop in fine detail at their own frame 56 (2.33 and 6.33 seconds on the final timeline). The shared timing is worth testing independently of the edit. The cause is unknown. No changes to deployed defaults.

### 23.4.6b | Increase guide density during transformation

The artist liked the blink, the elaboration and the imperceptible join in the first connected take. The wolf-to-porcelain dissolve missed the intended structural change. Test whether selecting intermediate recursive images can direct the route while LTX supplies motion in one continuous shot.

Reused the same workflow, seeds, prompt and endpoints for wolf 35 to G41. Added 36, 37, G39 and G40 at playback frames 32, 48, 56 and 72. Spacing from start to finish was 32, 16, 8, 16, 24 frames. Used the same strengths as the endpoints in each pass (0.70 then 1.00). The existing four-second second shot supplied all 96 remaining playback frames. One L40S job took 100.861 seconds for generation, sampled peak 43,334 MiB. Verified 97 raw frames, the joined eight-second cut and both panels at all 192 playback times.

The blink survived. The rim closes around the eye while the muzzle develops raised ridges. The largest changes cluster at frames 50-56. Frame 56 still shows a brief dip in fine detail. At the four new guide positions, mean absolute RGB error against their intended images dropped from 21.5, 29.3, 31.5, 33.5 to 8.6, 9.4, 12.9, 7.0 (0-255). This measures adherence only. Ask whether the transformation feels continuous or rushed before tuning timing. One result supports separating how many guides a transition needs from how much screen time to allow between them. No production changes.

### 23.4.6c | Give the same six guides equal time

The artist liked the blink, smooth animation and more graceful transformation in 23.4.6b. The main change still felt slightly fast. Kept the four-second duration for a timing comparison. Repositioned the same six guides at frames 0, 19, 38, 58, 77 and 96. Verified that only the eight intermediate frame indices across the two stages changed. One L40S run generated 97 frames in 97.554 seconds, with sampled GPU use peaking at 43,425 MiB. Reused the same second shot. Verified both eight-second videos and all 192 side-by-side frame pairs.

The wolf blinked twice. The eye closed into a rosette mostly around frames 38-43, well before the rosette guide at 58. The strongest eight-frame window averaged 7.06 levels of absolute RGB change per step, down from 11.12 on the previous take. This indicates less concentrated pixel change, with no guarantee of smoother perceived motion. Equal guide intervals gave the forming rosette more time on screen but the anatomical change still happened quickly. If slower transformation is the goal, consider a new intermediate image halfway between eyelids and fluted folds before extending the entire shot. Awaiting artistic review.

**Artist review and correction.** The artist preferred the one-blink, clustered version (23.4.6b). Even spacing produced several abrupt transitions. The lower eight-frame peak measured concentration, not smoothness. Across frames 1-95 the average absolute step-to-step variation of mean RGB change rose from 0.53 to 1.22. A separate optical-flow estimate on 448 x 252 grayscale frames also showed bursts around frames 58 and 77-80. These are within a single generated shot, before the join. Keep 23.4.6b as the reference. Guide timings changed relative to the eight-frame latent grid as well as relative to each other, so the cause remains open. Before spending on a longer shot, consider a modest adjustment to the successful schedule that preserves the blink window and grid alignment.

### 23.4.6d | Keep the opening and delay two guides

Started from the artist's preferred 23.4.6b. Changed only G39 and G40 from 56 and 72 to 64 and 80 in both LTX passes. All six guides now fall at 0, 32, 48, 64, 80 and 96. One L40S run generated 97 frames in 100.982 seconds. Sampled GPU usage peaked at 43,392 MiB. Verified the eight-second video and all 192 frame pairs against the sources, reusing all 96 frames of the second shot.

The wolf blinked once. By frame 60 the dark eye was still visible amid curled fur, then the radial folds closed over it near 64. The strongest eight-frame change moved from the interval starting at 49 to the one starting at 58. Mean absolute variation in consecutive frame-change scores was 0.48, compared with 0.53 in B and 1.22 in C. These numbers describe pixel changes only. The iris still disappears quickly, even with more time for the surrounding ridges to grow. Keep B as reference pending artist review. This does not isolate the effect of alignment.

## Milestone 23.4.5 | Describe the material growing on the surface (#138)

The artist wanted both the weight of a curved form and dense structure growing out of it. A recognizable silhouette filled with wispy lines was insufficient. The original prompt explicitly asked for filaments. In the matched flat-reference pair, changing the positive and negative text turned those strands into nodules around a recessed eye. That is a stronger result about prompting than any comparison between the two models.

**Matched frame 39.** Each branch consumed the same camera-adjusted Z-Image / RoPE frame 38. This is a test of adding a fresh reference after a shared history. Seed 17868645098551628409, denoise 0.63, Z-Image Base, 1792 x 1008, 30 res_multistep steps, simple schedule, shift 3 and CFG 4. Kept camera and feedback. Rechecked the graphs, receipts and reconstructed pixels for all eight new frames.

- A, no fresh reference (161.27 s). Turquoise coral growth followed the forehead and muzzle.
- B, original flat fractal (584.62 s). The eyes stayed recessed as small raised knobs filled the surrounding surface.
- C, original procedural sculpture (548.91 s). Orthographic rendering of recursively branching logarithmic spiral sweeps with raised pearl rows, gold bosses, depth buffering, ambient occlusion and directional shadows. Rendered locally at twice the target dimensions, then downsampled. The concentric pearl ridges around the eye gave the best starting point for a continuation. Colors, lighting and geometry all differed from B.
- D, C plus the aligned depth guide at 1.0 (429.83 s). The head shape was clearer but the ornaments appeared shallower. Checked nonzero updates on target samples and unchanged reference features at both inspected blocks over 60 passes. D reused C's cached reference trajectory. Times include loading and caching effects. B, C and D used the same 19 RoPE layers.

**One more second.** Followed C with four plain image-to-image steps at the original seeds, camera, denoise and feedback, keeping the new prompt through 43 instead of switching at 42 (546.55 s total). By 40-41 thick blue coils with amber edges had replaced the eye rings. The projecting muzzle carried smaller spirals through 43. FLUX still showed finer branching at 43. The combination of releasing the reference and holding the material direction is promising. We have not established that the 3D reference was necessary or that this sustains detail over longer takes.

**Reusable prompt pair.** Positive prompt follows.

> A dense, three-dimensional fractal organism growing across a curved sculptural surface. Thick, rounded, recursively curling ridges of cobalt blue porcelain, densely encrusted with thousands of tiny iridescent turquoise spheres and amber crystalline nodules. Each massive spiral subdivides into progressively smaller solid spirals, packed tightly together like an infinitely intricate coral reef. Deep shadowed crevices between overlapping formations, substantial physical thickness, soft directional lighting, ambient occlusion, extraordinary microscopic surface detail, photorealistic macro photography. The entire scene is filled with richly textured, tangible sculptural forms.

Negative prompt follows.

> Wispy filaments, thin lines, strands, hair, wire, floating particles, empty space, flat illustration, mathematical diagram, line art, neon outlines, smooth featureless surfaces.

**Lifecycle hypothesis.** Prompt for material, mass and light during transformation. Introduce the reference briefly, then give the new geometry room to emerge under the same material direction. Ask the artist to compare 40-41 and 43 before testing stabilization. A useful control would continue B under the same release schedule. Keep depth optional while its contribution is uncertain. Local study only, with the engine and deployed defaults unchanged.

**Artist review of 23.4.5.** Frames 40, 41 and 43 all worked. Frame 43 is the preferred underwater coral bloom. The appeal came from watching small beads develop into larger sculptural forms. For the scene lifecycle, give emerging structure time to develop before locking an anchor. Test the sequence of establishing the scene, introducing a reference with material direction, releasing the reference, allowing growth, stabilizing a chosen form and elaborating it. The observed depth-map effect was subtle. Keep it experimental.

**Reference or prompt?** The procedural reference had distinct rows of beads, but the prompt explicitly asked for spheres and even A produced rounded growth. A also inherited earlier reference influence through frame 38. The new artist-supplied reference has fluted spiral ridges, porous recesses and tiny beads at the edges. To distinguish the effects, first swap only the reference in C and repeat the release through 43. Then compare both references with the sphere and nodule wording removed, keeping the other controls fixed. Look for transfer of ridges and pores as well as palette. The reference swap changes several visual properties together.

### Experiment F | Does a fluted reference change the coral bloom?

Changed the secondary image at frame 39 only. Starting from the same RoPE-treated 38, the artist's fluted, porous reference replaced the beaded sculpture for one 19-layer RoPE step at native 1792 x 1008. Restarted the local ComfyUI process and continued frames 40-43 using the earlier E graphs with the same material prompt pair, seeds, denoise, camera and feedback. Neither branch used a depth guide. Verified the input to 39, all graph and image hashes, the recursive feedback pixels and both sides of the 180-frame comparison replay. ComfyUI requests totaled 1,218 seconds (622 at 39 and 596 for 40-43).

The fluted ring around the eye and pores above the brow were clearest at 39. The surface filled with turquoise beads again at 40-41. Both branches reached a convincing coral bloom by 43. F packed the curls closer together, with a folded, ridged canopy over dark crevices. The earlier C/E take separated the spiral centers more clearly. The sculpture was not necessary for bubbles in this run. Both references contain small rounded elements, the shared history already includes a reference and the prompt explicitly asks for spheres. To assess the wording, compare a matched run with sphere and nodule instructions removed. No engine or default changes.

### Experiment G | Can the prompt change what grows after reference release?

The artist liked F's underwater coral as a direction in its own right. G kept the same frame 38 and the artist's fluted reference on frame 39 alone. Frames 40-43 continued recursively without RoPE. Changed only the positive prompt throughout the five-frame sequence. Matched the initial pixels, reference, negative prompt, seeds, denoise, sampling, camera and feedback to F. No depth guide. Verified the graphs, recursive outputs and both panels of the comparison replay. Local ComfyUI requests totaled 1,127 seconds at 1792 x 1008.

> A dense, three-dimensional fractal organism growing across a curved sculptural surface. Thick, rounded, recursively curling ridges of cobalt blue porcelain branch into tightly coiled scrolls. The sides of every curl sprout smaller curling lobes, each repeating the same spiral at finer scales. Closely spaced fluted folds fan outward from recessed amber centers into intricate radial rosettes. Iridescent turquoise crests wrap around the curved surface, merging into the larger ridges in continuous sculpted relief. Deep shadowed crevices between overlapping formations, substantial physical thickness, soft directional lighting, ambient occlusion, extraordinary microscopic surface detail, photorealistic macro photography. The entire scene is filled with richly textured, tangible sculptural forms.

The eye became a fluted rosette at 39. Tight folds at 40 gave way to small scrolls across the brow and muzzle at 41. The centers opened into cups at 42. By 43, blue petal-like ridges framed a deeply recessed amber eye and swept down the muzzle. F filled much of the same area with turquoise beads. Frame 41 is worth comparing with the original FLUX curls before choosing an anchor. FLUX left more open space between finer branches. Its different starting history makes it a visual benchmark only.

The surface changed with the prompt even under the same reference. Several descriptions changed together, and each step fed the next, so we cannot assign the effect to a single word or separate its initial influence from continued prompting. Repeating G with the earlier beaded sculpture would complete the two-reference, two-prompt comparison. No engine changes.

## Milestone 23.4.3 and 23.4.4 | Can the curls wrap around the muzzle? (#138)

The artist identified a useful distinction. FLUX + Redux appears to use the wolf's forehead and projecting muzzle as a surface for new structures. Z-Image + RoPE reproduces very fine branching but tends to inherit the flat reference layout. Compare continuity of the broad volume, attachment of small structures to the surface and the ability to keep evolving separately.

**Release after 40.** In a clean local ComfyUI process we used the saved RoPE frame 40 and the original plain Z-Image graphs for 41-43. Removing the reference was the sole intervention. Seeds, camera, changing prompt, denoise, sampler and feedback matched. Recomputed all three inputs and outputs pixel for pixel. ComfyUI requests took 157.12, 157.23 and 153.27 seconds. At 42-43 a glass curl receded into a dark hollow with a foreground of fine floral strands. The scene regained depth while much of the nested fractal geometry disappeared. Only the first frame shares identical incoming pixels with continuous RoPE.

**Four inputs at 41.** Keep the existing 27-layer RoPE reference, prior frame and prompt. Add a depth guide from the established Z-Image frame 35. [Depth Anything V2 Small](https://huggingface.co/depth-anything/Depth-Anything-V2-Small-hf/tree/5426e4f0f36572d16453bbda7a8389317b1bef99) ran on CPU. Normalize relative depth between the 0.1 and 99.9 percentiles, smooth at sigma 10 pixels, and apply the accumulated camera transform once (1.17758x through 41). [Z-Image Base ControlNet Union 2.1 Lite](https://huggingface.co/alibaba-pai/Z-Image-Fun-Controlnet-Union-2.1/tree/755999a934909bd5832e20718bb7c639d2a63eb9) ran at strength 1.0. Both downloads were pinned and verified. The same input and same recipe as RoPE alone made this a paired comparison.

RoPE batches the reference alongside the target. A private adapter restricted ComfyUI's depth control to target samples and skipped reference inversion. Across 60 forward passes the first refiner and first main block checks each saw nonzero target updates and unchanged reference features at the point of control. The depth run took 669.23 seconds, versus 582.84 for RoPE alone. The isolated graph worked. The broad slope of the head and muzzle returned, but bright ornament clusters appeared to sit on hair-like strands. This falls short of the sculptural continuity we sought. One late intervention cannot tell us whether we can preserve the shape as the transformation starts.

[Experiment tracker #138](https://github.com/bmantoni/thematic-evolution-ai-video-generator/issues/138) links this to #137 and the scene lifecycle in #125. Pending artist review, consider one matched earlier intervention at 39 from 38. Keep physical prompting separate. If the effect holds, test capturing depth at establishment, carrying it through transformation, reducing reference influence at settlement, refreshing the map at accepted anchors and releasing old geometry on departure. All runs stayed local. No production change.

## Milestone 23.4.2 | Can Z-Image borrow fractal geometry? (#137)

We branched locally from the exact Z-Image frame 35. We replayed frames 36-45 with the same prompts, seeds, camera, denoise, feedback, 1792 x 1008 resolution and 30-step CFG 4 sampler. The new input was the original fractal reference, resized from 1600 x 900 with Lanczos to match the latent dimensions. The first generation used the identical starting pixels as the plain run. Later generations consumed their own branch's output, so differences accumulate.

[Untwisting RoPE](https://arxiv.org/abs/2602.05013) lets the image being generated attend to a second image during denoising. We used the [ComfyUI implementation](https://github.com/BigStationW/ComfyUi-Untwisting-RoPE/tree/99e4c57d515c62d31c233edc9a85d2cc78ac52b9) in a private instance. We used FlowTurbo-PC inversion with the active prompt, gamma 0.5, beta 2.5, high scale 1 to 0, low scale 1 to 1.4 and AdaIN 0.5. We approximated the Redux timing by enabling 5, 9, 13, 19, 23, 27, 30, 30, 27 and 23 of 30 layers. This heuristic has no calibrated equivalence to Redux strength.

- By 39-40 the wolf's muzzle had become a fan of curled filaments. The eyes and nose still organized the new forms. In the plain Z-Image run the wolf was much more recognizable here.
- At 42-43 the broad arc and fine curls of the fractal became dominant. Frames 44-45 kept the arc as the layer count dropped. The plain run produced loose floral strands. FLUX + Redux gave the curls stronger surface relief and more convincing depth in this comparison. The prompt change, denoise peak and full layer coverage coincide, so the cause of the shift at 42 remains open.
- All ten graphs and feedback steps were verified. The laptop averaged 550.45 seconds per generated frame versus 145.58 for the same plain Z-Image segment, about 3.8 times as long. The reference trajectory cache hit on 43. The run took about 92 minutes without cloud compute.
- A useful next test would branch from 40, drop the reference completely for 41-43 and leave the rest unchanged. Can a brief dose of reference conditioning establish the geometry while ordinary generation gives it depth? This is a candidate experiment pending creative review.

## Milestone 23.4.1 | When does the wolf become a spiral? (#137)

The original FLUX frame 45 was selected after a recursive journey from a wolf. A single text-to-image sample gave Z-Image no such opportunity. For Phase 1 we replayed frames 0-45 locally through ComfyUI with Z-Image Base, using the same starter, 1792 x 1008 crop, four source frames per second, prompts, seeds, camera, feedback and scene timing. We replayed the original anchor schedule (frame 0, then release) to keep timing comparable. This leaves automatic anchor selection on Z-Image for a separate test.

- The wolf retained fine fur well into the introductory shot. The first prompt change at frame 36 led to visible curls by 38. At 40-41 the eye sockets became deep spirals while the face was still legible.
- At frame 42 (10.5 s), the first cobalt-glass prompt coincided with an abrupt change. Three whorls took the places of the eyes and muzzle. The model interpreted "rosettes" as flowers. Frame 43 retained the three-dimensional swirls and a strong sense of movement. By 45 the fine silver strands stood away from a smoother background. The original FLUX result had much denser relief with small structures nested inside larger curls.
- The transition happened in a similar window on this run. The original FLUX workflow also received a fractal Redux reference from frame 36 onward. Z-Image used only text and the preceding image. Different conditioning and samplers make the reason for the differing surface detail uncertain. A common seed schedule does not guarantee equivalent noise.
- Local elapsed time from first submission through the last saved frame was about 112 minutes. Mean ComfyUI request time was 144.7 seconds per frame (30 steps, CFG 4, res_multistep, simple). FLUX used 20 steps, CFG 1 and Euler. These settings measure the cost of this recipe, not a minimum cost for Z-Image.

Review frames 40-43 together before choosing a keyframe for LTX. A low-cost follow-up would branch after 41 and vary only the destination prompt, describing solid relief with tiny whorls growing out of larger ridges and avoiding the ambiguous flower cue. The engine and deployed defaults remain unchanged.

## Milestone 23.3 | Keeping LTX weights for the next trial (#137)

The artist especially liked the lower half of the latest take. The silver loops swell, turn inward and settle into a more intricate crown, a good reference for future elaboration. The upper region was less convincing. Judge movement within each form as well as overall sharpness.

The standalone LTX lab now has a persistent, versioned Modal volume for the 22B distilled FP8 checkpoint, Gemma encoder and spatial upscaler. The model set totals 39,975,329,840 bytes. We checked the three SHA-256 values against pinned files during provisioning and again from a fresh read-only mount with network access blocked. The CPU jobs took 217.5 and 50.7 seconds respectively. The new local lab runner checks sizes and the manifest before requesting a GPU. Its render path has no provisioning step. Private inputs and outputs stay ephemeral. We checked the launch wiring locally with a simulated GPU and did not run a live render. Existing one-off scripts and the deployed renderer remain unchanged.

**Proposed hybrid trial.** Start at the original 1792 x 1008 wolf and carry recursive Z-Image generation through frame 45. Compare frames 36 through 45 to the same FLUX window and let the artist select a fractal with convincing depth. The FLUX take also had a Redux reference, so record that difference. Use the chosen frame as the common endpoint for a wolf-to-fractal transition and the start of a second clip to an elaborated Z-Image edit. Inspect the unblended join and both motion and texture before adding a camera move. Keep the independent cavern transition as a separate test.

## Milestone 23.3 | Matching the destination to frame 45 (#137)

The artist selected the Z-Image edit of the original frame 45. We kept the exact previous LTX workflow, prompt, both seeds and starting PNG. Only the destination changed. We reflected eight rows above and below the selected 1792 x 1008 PNG and verified that both inputs matched their source pixels after removing the padding.

The large sharpening at 3.08 seconds disappeared in this take. Across frames 73 to 75, the full-frame fine-detail measure rose 1.23% versus 77.4% previously. The largest two-frame rise in the final second was 2.25%. Mean luma at the midpoint was 75.8 versus 76.1 at the start, compared with 64.3 versus 76.1 in the earlier take. The lower curls swell into prominent loops, then recede as the smaller coral clusters form. The new guide differs in shape, extent of edits and texture, so this supports matching the endpoints without isolating sharpness as the cause.

There is a separate brief softening from frame 55 to 56 (12% full-frame drop, about 35% in the upper rosette). This coincides with the overlap of the two time windows used by the tiled decoder. Compare a single temporal window with the same saved latents before attributing it to the decoder. No latent archive was saved in this trial. Artist review pending.

**A fairer model comparison.** As the artist pointed out, frame 45 emerged over many recursive steps from the wolf, followed by selection for pleasing, intricate detail. A single text-to-image take has neither that history nor the same selection opportunity. Give Z-Image the same wolf, creative cues and candidate count, tune sampling for each model, and review the best frames and their surrounding motion before deciding on a default.

**Operations.** One L40S run, no retry. ComfyUI took 89.118 seconds, with 41.2 GiB sampled peak device usage. All 97 raw frames verified. The four-second export uses frames 0 through 95 at 24 fps. CPU setup took 340 seconds and the GPU sandbox took 116 seconds. The standalone lab uses ephemeral weights. The existing persistent volumes contain the FLUX and Redux stack. A separate persistent cache for the verified LTX, Gemma and upscaler files would avoid about 40 GB of downloads per future trial. No persistent storage changes or deployment.

## Milestone 23.3 | Z-Image keyframe pairs (#137)

We asked whether we can make both stills locally with a reproducible recipe, and keep the sharpness of the destination close to the start. The new pair starts from text alone at 1792 x 1008 with Z-Image Base BF16, Qwen 3 4B, ae.safetensors, shift 3, CFG 4, 30 res_multistep steps and the simple scheduler. Each destination takes the same starting PNG as input. We used ComfyUI's native noise masks and feathered compositing. The artist can keep the layout fixed by deciding where the new forms are allowed to grow. Masks are hand-placed for each composition.

- Seed 2303045 produced a brighter, more graphic scene with two ivory spirals. Editing their centers at 0.69 denoise (2303046) mostly redrew the spirals. Editing four surrounding regions at 0.84 (2303048) produced distinct gold fern shapes. Some look applied to the surface. Multiple settings changed between takes.
- The separate frame 45 test used the exact original FLUX image without padding and a Z-Image destination at 0.66 (2303047). The lower crown grew coral-like clusters and the upper rim changed more subtly. This is the closer comparison for the earlier LTX sharpness jump.

Mean absolute grayscale detail after subtracting a Gaussian blur of sigma 1 at native resolution was 1.106 to 1.091 for frame 45, 7.564 to 7.409 for the ivory spiral centers and 7.564 to 7.613 for gold branches. Unmasked pixels matched exactly outside the rectangles. This image-wide score includes those fixed areas and speckled textures. It cannot establish visual complexity or predict temporal continuity. Each local generation took 154 to 160 seconds. We archived the API graphs, model hashes, inputs needed for replay and local runner privately. No new video or Modal call. Creative review pending.

## Milestone 23.3 | Growing a second generation of curls (#137)

The artist approved an edited version of frame 45 as the destination. It preserved the large rosettes and central gap and added smaller curls to the upper silver rim and lower crown. This test asks whether LTX can connect a specific change inside one scene. Connecting a fractal to an independently generated cavern remains a separate test.

We kept Experiment B's prompt, seeds, 97 frames, sampling schedules and two spatial passes. The installed ComfyUI 0.46.0 LTX-2.3 first/last template pairs LTXVAddGuide at 0 and -1. We adapted that pattern to both passes in place of the start-only injection. Both guides used 0.70 at 896 x 512 and 1.0 at 1792 x 1024. We removed the extra guide latents before upscaling and again before decoding. The 1659 x 948 target scaled to the same 7:4 canvas as the start. We cropped eight rows from each edge vertically, exported frames 0-95 at 24 fps and kept frame 96 separately. No input still was substituted into the output.

**Initial read, pending artist review.** The lower arches form in the first second and develop smaller curled tips. The smaller curls under the upper arch appear later, around 2 to 2.7 seconds. These changes follow different schedules and persist. Tracked upper and lower regions turned less than one degree each across displayed frames, versus about 18 and 21 degrees in B. Both guide handling and the second reference changed. The take does not isolate their individual effects.

**Continuity remains open.** Mean luma at 768 x 432 fell from 76 to 64 at the midpoint and returned to 74. The largest adjacent change came at frame 74 (3.08 s), when fine surface texture snapped into focus. The mean absolute luma difference between generated frame 96 and the resized target was 4.93 on a 0-255 scale at the delivery crop. Inspect the last second before using this technique to join shots. A useful next control would match the target's sharpness and lighting to the opening image while retaining the new structures.

One L40S generation took 87.983 seconds in ComfyUI and peaked at a sampled 41.1 GiB. CPU and GPU sandbox wall times were 217 and 112 seconds. All 97 PNGs verified after download. No paid retry or deployment change.

## Milestone 23.2.1 · Native-resolution LTX on Modal (#137)

The existing v1.4.0 image uses the same ComfyUI revision as the laptop. We pinned the local LTX graph and changed only the input name, dimensions and output path. A private CPU sandbox in visualizer-dev checked all 19 required node types and verified both Hugging Face files against the same digests used locally. The image and workflow passed a separate checksum check before the network-isolated L40S started.

The first attempt stopped at Gemma prompt encoding. Triton required a C compiler that the slim image did not contain. No frames were generated. Merely loading all the nodes on CPU had missed a runtime dependency. We built an isolated derivative with GCC, G++ and development headers. The build compiled and loaded a small shared library using the Python headers before the approved retry. The standard renderer and release registry are unchanged.

**One successful retry.** ComfyUI generated 97 frames in 96.281 seconds on the L40S. We verified every frame after retrieval, removed eight mirrored rows from each vertical edge and encoded 96 frames at 24 fps for exactly four seconds. Frame 96 is the separate endpoint. Peak sampled device usage was 40,446 MiB (39.5 GiB). The CPU and GPU sandbox wall times were 346 and 149 seconds respectively, including startup. At list rates that suggests about $0.10–$0.12 in compute for the retry, excluding build, storage and transfer. The pinned model files used temporary volumes.

**Creative result.** Pink beads and bright turquoise rods formed a lattice in front of a nearly stationary fractal. By about 2.5 seconds the foreground was largely established. The laptop take had softer, curved stems and continued moving. At a common 768 × 432 viewing size, average absolute luma change between adjacent frames during the last second was 0.31 levels on Modal and 3.53 on the laptop. This measures pixel change, including lighting. A similarity fit to the surviving background features found essentially no forward zoom in the large take.

The same prompt and seed yielded very different motion at different sampling dimensions. A single pair cannot separate the effects of latent size, random noise and hardware. To preserve a favorite performance, compare an upscale of the original clip with a fresh high-resolution generation. For more deliberate growth, try a prompt that describes the existing curls subdividing along their own surfaces.

### Two-stage LTX with a surface-focused prompt

We combined two changes in a single approved Modal run. The prompt asked the existing silver edges to divide into finer curled ridges, with teal light under the glass, amber petals briefly flushing magenta and dark spaces staying open. The first pass used 896 × 512, seed 2302045, image strength 0.7 and eight Euler steps. We doubled the video latents with the [LTX-2.3 spatial upscaler](https://huggingface.co/Lightricks/LTX-2.3/blob/c1521179de480464f366a98a9d9b2acc4cc097b9/ltx-2.3-spatial-upscaler-x2-1.1.safetensors), reapplied the same frame 45 at strength 1.0 and refined with three steps and seed 42. The checkpoint and [distilled sampling schedules](https://github.com/Lightricks/LTX-2/blob/main/packages/ltx-pipelines/src/ltx_pipelines/utils/constants.py) were shared across the two passes. We verified all 97 source PNGs and cropped the padding for 96 displayed frames at 24 fps, 1792 × 1008.

**Visual read pending artist review.** The neon lattice disappeared. The large forms moved against each other throughout the shot, with the dark gap still visible. The result looks more like motion in depth than sustained subdivision. The requested traveling color pulses were subtle at best. The first second softened some of the very fine texture. Because both the prompt and workflow changed, this comparison cannot identify which removed the overlay.

At a common 768 × 432 viewing size, mean absolute luma change per adjacent pair in the last second was 3.01 levels versus 0.31 in the original one-pass take. The motion persisted, although this measure also counts lighting and camera movement. ComfyUI reported 80.2 seconds versus 96.3 for the earlier run. Device memory peaked at a sampled 40.4 GiB. CPU and GPU sandbox wall times were about 206 and 102 seconds, suggesting $0.07–$0.08 in compute at list rates before storage and transfer. The workflow stayed private and the deployed default did not change.

### Experiment A | Lower first-pass image strength (#137)

The owner saw two rotating forms in the two-stage take, with no detached overlay. To see whether a looser starting image would encourage growth, we changed only node 9 from 0.70 to 0.50. We checked the original graph against its receipt and verified the single-field difference. Both seeds, prompt, frame 45, sampling schedules and second-pass strength of 1.0 stayed fixed.

Feature tracking suggests that the new take moves more like a camera roll. Across displayed frames 0 to 95 the upper and lower regions rotated approximately 28 degrees each, compared with 13 and 2 degrees in the baseline. These are separate similarity fits to surviving tracks at 768 x 432, not a reconstruction of the camera. After compensating each region for translation, rotation and scale, the petals and shading shift but the same curls remain recognizable. No clear persistent subdivision or detached lattice appeared. One seed cannot establish a general relationship between strength and motion. A useful next control is to restore 0.70 and change only the prompt to hold the view steady while one specific rim divides.

One L40S run took 82.097 seconds in ComfyUI and peaked at a sampled 40.4 GiB. CPU and GPU sandbox wall times were 227 and 104 seconds. All 97 frames verified. The four-second export uses frames 0 through 95 at 24 fps and 1792 x 1008. No retries or deployment changes.

**Storyboard idea from the artist.** Experiment A's rotation has value in its own right. Let a new structure develop, give the viewer time to recognize it, then turn the view to explore its depth. Treat growth and rotation as separate creative beats with separate success criteria. This take gives us a visual reference for a rolling, three-dimensional feel. We have yet to demonstrate a controlled orbit around an object or a repeatable rotation setting.

### Experiment B | A locked-camera prompt (#137)

We returned to the original two-stage take at first-pass strength 0.70. Only the positive prompt changed. It asked both large forms to stay fixed while the scallops on the upper silver rim split in pairs. Teal light would follow the split and the smaller curls would persist. Keeping the starting image, both seeds, second-pass strength and all sampling settings identical made the original take the direct comparison.

The framing still moved. Between frames 0 and 95 the upper and lower regions turned about 18 and 21 degrees, respectively. The original turned 13 and 2 degrees. In close-ups corrected for each region's motion, the same silver curl stayed beside the amber rosette. The relief and focus varied but there was no convincing wave of lasting splits. The detached foreground lattice did not return. This is one prompt and seed. It shows the limit of this particular instruction, not a limit on what LTX can generate.

A useful next test would keep the composition fixed in two keyframes and deliberately give the second one a subdivided rim. Check the intermediate frames for connected growth, melting or a dissolve, then check whether the new branches survive. This would test a smaller structural change before attempting a whole new scene.

One L40S run took 79.718 seconds in ComfyUI. Peak sampled device use was 40.4 GiB. CPU and GPU sandbox wall times were 122 and 105 seconds. All 97 frames passed verification. We encoded 96 frames at 24 fps for four seconds at 1792 x 1008. No paid retry or deployment change.

## Milestone 23.2 · Can the rosettes grow in a video? (#137)

We started with Crystal Valley frame 45 alone. The prompt asked for a slow push toward two rosettes, magenta centers, translucent filaments that uncoil into smaller spirals, and a ripple of teal light while the large arms keep their shape. There was no target image. We tested continuing an idea here. Whether an image generator can establish a compelling new scene in a few freer steps is a separate question that the strongly stabilized Z-Image trial left open.

We used ComfyUI 0.46.0 with the [distilled LTX-2.3 FP8 checkpoint](https://huggingface.co/Lightricks/LTX-2.3-fp8/tree/91eda216f820e5ecb3d17dc9fe3b7cdaf56b587d) and [Gemma 3 12B mixed FP4 encoder](https://huggingface.co/Comfy-Org/ltx-2/tree/ccde4ba417d7900669fd56dd292a883cee11ff37/split_files/text_encoders), downloaded directly and verified with SHA-256. One pass, eight Euler steps, CFG 1, first-frame strength 1, seed 2302045. We rescaled the whole source to 768 × 432 and mirrored eight rows above and below. The model produced 97 frames at 768 × 448. We removed the padding, encoded the first 96 at 24 fps and kept the endpoint separately. No interpolation, upscaler or audio track.

**Observation.** Around two seconds, thin teal strands began crossing the dark gap. They lengthened into curved stems and several centers turned pink. These changes survived to the end while the larger curls remained easy to recognize. The effect looked floral. We did not get clear nested spirals inside each bead. The image drifted upward with modest local movement. A similarity fit to 808 surviving feature tracks estimated only 1.012× scale over four seconds. The recursive controls had an explicit 1.31× zoom. The motion and growth are promising, but directed camera travel remains open.

ComfyUI reported 47.8 seconds from execution start to success. The polling client saw completion after 51 seconds. Sampled total GPU usage reached 11,152 MiB. The earlier 1792 × 1008 image tests used a different pixel count, prompt, camera and 4 fps source cadence. Their 20- and 38-minute runtimes cannot establish a general speed advantage. No paid resources were used.

**Follow-up.** Test independent keyframes separately. For a higher-resolution check we prepared an offline copy of the graph using the original 1792 × 1008 image padded to 1792 × 1024. The unpadded pixels match the source exactly. A future Modal trial needs a compatible runner and approval. Keep the released engine unchanged while evaluating the roles of scene creation, elaboration and guided transitions.

## Milestone 23.1 · Can Z-Image Base grow a spiral? (#137)

We tried [Z-Image Base](https://huggingface.co/Tongyi-MAI/Z-Image) in a separate local ComfyUI workflow. The [pinned ComfyUI files](https://huggingface.co/Comfy-Org/Z-Image/tree/94d47a468ec820d29a5dc09d4642539d76d49542/split_files) supplied the BF16 model and Qwen3-4B text encoder. The existing ae.safetensors matched the published digest. The two workflows therefore share an autoencoder. We verified all three SHA-256 hashes and replayed all 16 FLUX camera inputs and processed outputs exactly before sampling.

Starting from Crystal Valley frame 45, we used the prompt asking for nested spirals inside each bead. Both runs used the same seeds, 1792 × 1008 crop, camera, anchor, denoise, blend and corrections across frames 46–61 at 4 source frames per second. The initial PNG sent for sampling matched byte for byte. Later inputs depend on each model's own result. We kept the zoom without generation as the reference.

| Workflow | Sampling | Secondary reference | Local time for 16 frames |
|---|---|---|---|
| FLUX.1 Dev | Euler, simple, 20 steps, CFG 1 | Redux through frame 49 | 19m 49s including processing |
| Z-Image Base | res_multistep, simple, 30 steps, CFG 4, shift 3 | None | 38m 07s summed request times |

Z-Image took a median of 141.3 seconds per request after the first. Peak sampled device usage was 11,326 MiB across all processes. No paid compute. These are workflow timings on one laptop, with different sampling settings and timing boundaries.

**What survived.** Two magenta centers appeared at a junction in frame 46, visible in both the raw prediction and the final frame. They faded by 49 even in the next predictions. Both workflows kept the spiral and beads, but neither showed convincing new branches persisting through frame 61. Final high-pass luma correlation with the aligned zoom was 0.707 for Z-Image and 0.658 for FLUX. Higher correlation means closer to the starting texture. It cannot demonstrate growth. Mean luma was 73.8 and 73.9 respectively, with a zero-valued color channel in 1.21% and 1.38% of pixels.

**Decision pending visual review.** Keep FLUX as the baseline. The shared stabilization schedule may draw both takes back toward frame 45. Test whether a successful new detail survives when promoted to an anchor before attributing the loss to either generator. This trial leaves independent keyframe creation, secondary reference control and video transitions open.

## Integration check after 21.3 (#136)

Offline replay of the saved High take still selected frame 45 with normalized measurements and missed the cavern with both detectors. Both detectors agreed on all three local branches. They selected 29 and 48 on the cavern take, 29 alone on the first forest take, and 29 and 49 on the revised forest. The nested branch test checks that editing the next scene and resuming after the parent moves preserve the original measurement boundary.

## Milestone 22.4 · Where the fractal loses texture (#136)

We moved diagnostics ahead of timing and fallback changes. Starting with the same High frame 45, we generated frames 46–61 locally three times through ComfyUI at 1792 × 1008. The 48 submissions used matching prompts, seeds, sampler settings and Redux schedules across runs. The camera and pre-cut history were identical. Each run kept the original missed anchor so a change in stabilization could not explain a change in texture. The starting frame, first camera input and first prediction matched byte for byte.

In the direct run, each FLUX prediction went through the next camera step with no blend or correction. The second treatment used the existing frequency-aware blend alone. The full treatment added color and luminance coherence against the same wolf starter. The table shows **the last frame**. Edge coverage and color endpoints follow the [feedback measurements](frame-analysis.md#diagnose-contrast-and-color-drift).

| Frame | Mean luma | Strong edges | Any channel at zero | Color span |
| --- | ---: | ---: | ---: | ---: |
| Common starting frame 45 | 78.8 | 0.81% | 0.17% | 47.8 |
| Direct FLUX, 61 | 102.0 | 11.90% | 0.04% | 25.8 |
| Blend alone, 61 | 96.2 | 0.38% | <0.01% | 27.8 |
| Full processing, 61 | 79.3 | 2.18% | 5.1% | 47.3 |

The beads became regular ribs in all three. That change can happen without the blend or either correction. The camera, prompt, denoise, Redux and image-to-image recursion remained common to all runs. The blend softened the ridges. Corrections held the palette and brightness close to the starter but pushed more reds to zero. Direct recursion had the strongest edges and the least remaining color separation. Sharpness alone would reward the wrong result.

Across 16 full-processing frames, strong edges averaged 1.30% after generation, 0.84% after blending and 0.95% after both corrections. Pixels with a channel at zero averaged 0.13% after blending, 1.45% after color matching and 2.69% after luminance matching. We reproduced the corrected images exactly from the captured inputs. On those same inputs, replacing the guarded blend with a linear mix gave 0.97% strong edges after correction. This is a single-step comparison. It does not establish how a separate linear recursion would develop.

The local experiment ended at 15.25 seconds, before the 19-second cavern cue. In the original late frame 119, strong edges already covered 12.86% of the source and 12.78% after encoding. Only 0.05% of the source was near white. The late appearance was present before finishing. We have not isolated its full cause or tested cavern recovery here.

### Matched continuation with the fractal stabilized

We replayed the 46 verified source PNGs through frame 45 and opted into the normalized detector for the search starting at 36. This is an experimental override of the usual branch behavior, which preserves an in-progress search. CPU CLIP and the visual checks selected frame 45 at 70.220. We generated 46–61 once locally with the saved full-processing workflow, seeds, camera, Redux schedule and color settings. The scene controller changed the anchor contribution, denoise, feedback blend and prompt together. The existing elaboration prompt asked to keep the spiral and beads while moving teal light along the filaments.

At 15.25 seconds the camera had zoomed 1.31×. We compared the two generated continuations against frame 45 resampled once along the same camera path. The stabilized version kept the small beads around the curls, while ordinary feedback turned them into ribs. The stabilized rosette gained stippling on its blue center that was still visible after Redux ended. The larger forms closely followed the camera-only view.

| Frame 61 | Fine detail correlation with camera-only view | Strong edges | Any channel at zero |
|---|---:|---:|---:|
| Original feedback | 0.012 | 2.18% | 5.10% |
| Stabilized | 0.658 | 0.23% | 1.34% |
| Camera only | 1.000 | 0.36% | 0.11% |

Correlation here compares high-pass luma in the central 80% of each dimension. It measures retention at matching positions. A still zoom scores perfectly, so it cannot tell us whether the artist sees interesting growth. The four seconds demonstrate preservation and some surface change. They leave sustained growth of smaller structures and the later cavern transition open. A useful next comparison would keep the same settings and change only the elaboration prompt to ask for new branches inside each curl.

## Milestone 22 research · Can a zoom reveal new worlds inside a bead? (#136)

**Blog idea — Why a sharper fractal can have less detail.** Show the same curl in three synchronized crops from frames 45–61. Ordinary recursion turned tiny beads into hard ribs. Stabilization kept the beads and added stippling. A camera-only zoom preserved their shape perfectly, yet invented nothing. Ask the viewer which surface feels alive before showing the measurements. Use only cleared images for publication.

### What the research explains

- [REED-VAE](https://arxiv.org/abs/2504.18989) isolates damage from repeatedly encoding and decoding an image, even without a generative edit. A useful control for our workflow would pass the same source through the FLUX autoencoder repeatedly with no sampling or camera motion.
- [FreqEdit](https://arxiv.org/abs/2512.01755) documents texture loss alongside increasingly sharp outlines in repeated edits with FLUX.1 Kontext and Qwen-Image. We observed a similar pattern with FLUX.1 Dev. The models and tasks differ, so the cause remains open.
- [ForceEdit](https://arxiv.org/abs/2612.16323) studies accumulated drift and the risk that a strong original reference reverses intentional changes, including experiments with Klein 4B. An anchor needs a release. One idea is to promote a successful elaboration to the next anchor.
- [Generative Powers of Ten](https://research.google/pubs/generative-powers-of-ten/) jointly generates related views at multiple scales with different prompts. That suggests a creative test. As the rosette fills the frame, ask the silver beads to open into smaller branching spirals with amber tips.

These papers give us hypotheses. None benchmarks our full zoom, Redux, feedback and color pipeline. The [matched continuation](#matched-continuation-with-the-fractal-stabilized) showed retention and small surface changes. It left open how to sustain growth over many scales.

### Two ways to animate the same scene

An artist who builds custom animation software described both Deforum-style frame recursion and stitching video sequences. The artist favored FLUX and Z-Image and disliked Wan. We don't know which checkpoints were used, which videos used each approach, or whether the two paths ever run together. That gives us a creative lead. We still need our own comparison.

**Image experiments.** Start with [Z-Image](https://huggingface.co/Tongyi-MAI/Z-Image). The 6B base model supports full guidance and a longer sampling schedule. [Turbo](https://huggingface.co/Tongyi-MAI/Z-Image-Turbo) prioritizes speed. [Diffusers documents image-to-image generation with adjustable strength](https://huggingface.co/docs/diffusers/api/pipelines/z_image). Compare the base model with FLUX before optimizing speed. The [ComfyUI setup](https://docs.comfy.org/tutorials/image/z-image/z-image) shares an autoencoder between Base and Turbo. The [ComfyUI example](https://github.com/comfyanonymous/ComfyUI_examples/blob/master/z_image/README.md) identifies it as the FLUX.1 autoencoder. Keeping that component fixed gives us a useful comparison, though any loss from repeated encoding may persist. [Klein 4B](https://huggingface.co/black-forest-labs/FLUX.2-klein-4B) can take multiple references, and [Qwen-Image-Edit-2511](https://huggingface.co/Qwen/Qwen-Image-Edit-2511) targets drift in image edits. Their editing controls differ from our current denoise and Redux settings.

**Video experiments.** Try a short clip guided by frame 45, then try a clip with a deliberately designed destination. [LTX-2.3 in ComfyUI](https://docs.comfy.org/tutorials/video/ltx/ltx-2-3) has templates for both. [LTX-2.5](https://github.com/Lightricks/LTX-2) also offers keyframe conditioning. [HunyuanVideo 1.5](https://huggingface.co/tencent/HunyuanVideo-1.5) provides another image-to-video option. Keep [Wan 2.2](https://docs.comfy.org/tutorials/video/wan/wan2_2) as a comparison. Generating a sequence together reduces the number of times we feed a finished image back into the model. Chaining clips can still introduce visible seams or drift.

**Proposed comparison.** First change only the FLUX elaboration prompt. For other models, match the source crop, intended camera path, duration and creative instruction. Tune each sampler separately and log differences in resolution, references, cost and latency. Compare against the camera-only zoom at a common display size. Look for beads that survive, new branches that persist across frames, motion beyond a zoom, and a clean handoff into the next scene. Judge a first-to-last-frame test separately because it gets the destination in advance. A hybrid could use image generation to design keyframes and video generation to move between them. Test the pieces in isolation before changing the engine.

**Deployment note.** The [FLUX.1 Dev terms](https://huggingface.co/black-forest-labs/FLUX.1-dev/blob/main/LICENSE.md) distinguish using outputs commercially from hosting the model commercially. [Redux](https://huggingface.co/black-forest-labs/FLUX.1-Redux-dev) also has noncommercial model terms. The linked Z-Image, Klein 4B and Qwen checkpoints list Apache 2.0, as does [Wan 2.2 TI2V-5B](https://huggingface.co/Wan-AI/Wan2.2-TI2V-5B). [LTX](https://huggingface.co/Lightricks/LTX-2.3) and [HunyuanVideo](https://github.com/Tencent-Hunyuan/HunyuanVideo-1.5/blob/main/LICENSE) have separate community terms. Check each component and intended territory before offering a service.

### Asking the beads to branch

We repeated frames 46-61 locally at 1792 x 1008, changing only the effective elaboration prompt. The new text asked each silver bead to blossom into a miniature branching spiral, with crystalline filaments between curls and magenta rosettes inside the glass. We checked each cue against the previous stabilized run. The anchor, seeds, sampling, camera, reference schedule and blend were identical, as was the first uploaded PNG.

Both takes retained the beaded surface. Minor shading and texture changes appeared on the left spiral, but we saw no convincing new branches or nested rosettes. Across 16 frames the mean absolute difference between takes was 1.96 levels per RGB channel out of 255 in the raw predictions, 1.10 after blending and 1.13 after correction. The prediction gap stayed small after Redux ended at frame 50. Later predictions depend on different recursive inputs, so these are differences between trajectories, not isolated measurements of text conditioning.

Under these settings, changing the words alone did little. The test does not establish a limit of FLUX. Before another continuation, compare both prompts on one identical saved post-Redux input at several denoise strengths, keeping a single seed. Inspect the raw predictions for new structure and preservation of the main spiral before deciding how much of each to blend back.

## Milestone 22.1 · Measure scenes at a common scale (#136)

The 30-second High take kept fine fur through the wolf opening. The spiral had intricate rosettes, then flattened into hard outlines. The cavern never appeared. The source PNGs already showed this before interpolation. On the last frame only 0.05% of pixels reached luma 245, yet 12.86% had a local luma range of at least 100 across a 5 × 5 neighborhood, up from 4.54% at frame 90. This describes the symptom. It does not isolate a processing stage.

The initial detector measured texture with fixed pixel filters. On the High take its best score at the end of the fractal search was 68.894, below 70. Extending the analysis by one frame in a diagnostic replay produced 70.779 at frame 52. Before changing timing, we tested whether the *measurement scale* alone could explain the miss.

We used the same High PNGs at three sampling sizes for the visual checks and kept the original CLIP inputs, camera, thresholds and four-second window. Each row measures the same content. These were not three separate generations.

| Visual input | Original fractal choice | Normalized choice | Cavern in either pass |
| --- | --- | --- | --- |
| 1024 × 576 | 45 | 45 | None |
| 1536 × 864 | 51 | 45 | None |
| 1792 × 1008 | None | 45 | None |

Frame 45 (11.25 s) retained the tiny bead-like curls. It scored 70.220 after normalization. That narrow margin makes nearby cases worth testing. Both selectors kept 29 and 48 on the earlier Low cavern branch. The original Low Modal take and first forest still selected 29 only. The revised forest still selected 29 and 49 despite showing tendrils rather than a convincing forest. Scale normalization cannot resolve that recognition error. Separate visual-only replays on the original Medium footage retained 40 and 50 for Crystal Valley and 40 alone for Fractal Hold.

**Decision.** Bound the long edge of the grayscale measurement copy at 1024 pixels for automatic scenes. Keep manual holds and native frame diagnostics intact. Pin the behavior across continuation and retain the prior detector on searches already underway at a branch cut. See [offline replay](frame-analysis.md#compare-scene-detection-at-two-scales).

This was an offline test. The images after frame 45 still reflect the original feedback loop. A future generative comparison must start before the fractal search to assess the resulting motion, contrast and next transformation. No new GPU run or release was made.

## Milestone 21.3 · When does an edit really start? (#130)

An artist choosing frame 39 expects everything through that frame to stay intact. In an offline Windows test of the wolf storyboard with synthetic frames and recorded anchor positions, replacing all three prompts at frame 40 worked at that cut. Raising the destination denoise to 0.7 changed the previous scene's release at frame 38. The CLI suggested keeping through 37 and that preview passed. We use the renderer's own easing calculation because the first affected frame depends on the actual anchor and scene length.

The Linux integration test used a simulated ComfyUI server. A scene at bar 6, beat 2 stayed at frame 42 at 120 BPM and 4 source FPS. A second branch changed zoom and sampling steps, inherited the first take's seed variation and kept the post effect. It resumed after the edited copy and parent were taken away. These tests check timing and recovery. The artist still judges the imagery.

## Milestone 21.2 · Replay the opening, generate the ending (#130)

A branch keeps the original clock. Starting a six-second storyboard with frame 39 as a new starter would lose the camera path, color reference, scene selection history and seed indices. Instead, copy the encoded PNGs into an independent job, verify them against the parent's hashes and replay the same state reconstruction used for resume. The new take records its parent, cut, engine, seeds and expected frame settings. The original storyboard and reference files travel with it.

In the synthetic control, a cut during the opening scene's evolution reproduced the remaining frames and the scene decisions with the original seeds. In a second test we interrupted the alternate ending after three new frames. With the parent and input bundle moved away, the child resumed without repeating those three calls. A changed kept frame halted recovery before any further generation.

**Frame 39 reproduction.** The Windows CLI ran the local scene environment against the Linux checkout. The older Windows validator needed rebuilding for scene support. With the downloaded 16-second take and its original bundle, the CLI preserved source frames 0–39 and changed only the seeds for 40–63, using base seed `204039` with the original indices. ComfyUI completed exactly 24 requests in order. Generation took 10m 10s. Replay recovered anchors 0 and 29 and the new ending settled at 48.

The parent PNG hashes still matched the download report. All 64 source PNGs and 384 RIFE PNGs matched the earlier scripted alternate take byte for byte. The MP4 file hashes differed across FFmpeg builds, but the decoded video hashes matched and SSIM was 1.0 across all 384 frames. This is a same-machine reproduction of the alternate ending. It does not imply that identical seeds will give identical frames on different GPUs.

## Milestone 21.1 · Choose the last frame to keep (#130)

The useful question in the wolf experiment was where to stop preserving the first take. The frame study already let us scrub the source images, so its picker now puts the last kept image beside the first one that would change. The copied command uses the source index directly. At 4 FPS, keeping #39 leaves 24 new source frames in the 16-second example.

The preview reads checkpoint records without invoking recovery, which can publish pending files. Local jobs keep their inputs. For downloaded jobs, the original bundle supplies the storyboard and images and the receipt verifies their identity. A synthetic three-scene test exercised the command, both images, keyboard stepping and the final allowed cut without using private footage or a worker.

## Keeping examples usable across releases

The sample library now gives each release one complete storyboard. The wolf and ceramic boards each fit in a small CLI bundle. Earlier productions can still be inspected directly with `chain_flux.py --dry-run`. A clean checkout needs to work without any of our private starters, so the sample tests assemble both bundles from repository files and check the planned frame counts.

The published v1.4.0 engine includes files at their original sample paths. We moved deployment fixtures out of the sample library and mapped the new source locations back to the original paths when staging the worker. All 28 packaged files matched the registered digests after the move.

## Milestone 20.4 · What survived the move to Modal (#127)

We ran the 16-second wolf board once on the candidate. The worker's full plan matched the local take, including all 64 seeds. The starter files encoded differently but the decoded pixels matched exactly. The first generated PNG differed by only 0.36 levels per RGB channel on average. Small differences accumulated as each output became the next input. We have not isolated the source of the first difference.

The wolf preserved its fur and palette. The local spiral settled on frame 28 and the Modal spiral on 29. Both continued to change, with longer silver curls locally and tighter rosettes on Modal. The canyon was the decisive difference. At frame 49 the local valley filled the screen. The candidate showed a sunset through a small arch at the bottom. The ornament continued to dominate. A replay matched the worker's decisions and showed that the destination check never passed during frames 46–55. Stabilization cannot complete an unfinished transformation. For the next comparison, try directing the camera through the arch until the landscape fills the frame, starting from the same saved spiral.

**Timing.** One L40S worker took 10m 19s. Generation took 569.4s, or 8.9s per source frame. The local take combined 46 reused frames with 18 new ones, so we compared the 62 within-run save intervals, averaging 26.1s. That suggests roughly three times the throughput. CPU CLIP used 0.69s for initialization, 0.95s for 16 images and 0.06s for three prompts. The CLI estimated $0.38–$0.42 compute, excluding storage and transfer. Local RIFE and verification brought elapsed time to about 11m 18s. The artist accepted the release after reviewing a local alternate ending.

**Try a different ending without losing the spiral.** We copied Modal source frames 0–39 byte for byte, replayed the anchors at 0 and 29 and changed the seed sequence from frame 40. The only plan changes were the final 24 seeds. Local ComfyUI opened the scene into a full cavern and selected frame 48. The new take also changed hardware, so the comparison cannot isolate the effect of seeds alone. [Milestone 21](https://github.com/bmantoni/thematic-evolution-ai-video-generator/issues/130) will turn the manual experiment into a branching workflow.

**Release decision.** Pin v1.4.0 to the tested candidate and publish the updated client before switching the default. The previous client cannot read the expanded manifest. Keep its engine ID selectable in the new client.

## Milestone 20.3 · Rehearsing the scene engine on Modal (#127)

[PR #129](https://github.com/bmantoni/thematic-evolution-ai-video-generator/pull/129) merged at `9fb4952`. [Deploy Engine](https://github.com/bmantoni/thematic-evolution-ai-video-generator/actions/runs/51479371927) registered candidate `cf262b60dfc48e2ab29cfe2db57a6ebe1c39af0503da7b9ea444ee7ba00d5365` on the first attempt. The build step took 1 minute 43 seconds, including an image and text check with CPU CLIP. The 14-second CPU rehearsal step verified ComfyUI graph discovery, both read-only inventories and the receipt.

We compared the registered manifest with the 28 files staged from the merged commit. The three prior releases and four job pins were unchanged, with v1.3.0 still the default. The CLI accepted the approved 16-second board against the candidate and planned 64 source frames. The rehearsal generated no frames. The next test needs to show that the spiral and canyon arrive and retain their texture on the GPU.

## Milestone 20.2 · Matching scenes on the CPU (#127)

Running the same storyboard on two targets requires the same destination checks. An engine can contain the scene code without having the model. Require an explicit `clip-b32-v1` capability and check the model before starting ComfyUI. Keep the previous worker archive unchanged so old jobs can still verify their pinned runner. The cloud report gives source-frame anchor choices and matcher timing without the artist's prompts.

**Offline comparison.** In WSL with the candidate's CPU dependencies, the matcher reproduced both 64-frame takes. The approved take settled at 0, 28 and 49. The earlier take settled at 0 and 28 and skipped the missing canyon. The approved replay took 0.40 seconds for matcher startup, 0.34 seconds for nine images and 0.02 seconds for three prompts. These are local measurements. Measure again during the Modal trial.

**Recovery.** With the real CPU matcher and a ComfyUI stand-in, a 12-frame Redux test stopped after nine frames. Resume generated the last three and reproduced every uninterrupted frame hash and anchor. This checks recovery mechanics. The candidate image build and live creative comparison are still pending.

## Milestone 20.1 · Packaging scenes without losing older engines (#127)

The v1.3.0 engine has a 24-file manifest. Its identity would fail validation if we simply extended the list of required files for all releases. Keep that layout as format 2. Format 3 adds the four scene runtime modules. The candidate build and local engine fingerprint share their list. The Docker build checks that the modules import without a GPU. Cloud scene submission stays disabled until we package and verify the matcher and enable it in the worker.

**Offline review.** A copy of the registry contained three releases and four pins. Registering a simulated 28-file candidate, switching defaults, selecting v1.3.0 explicitly and rolling back preserved every existing release and pin. No image was built or published. The v1.3.0 ZIP checks the default against format 2 before resolving a requested version. Publish the updated CLI before promotion so users can continue selecting the old engine.

**Keep the matcher on CPU.** On the local Windows renderer the quantized CLIP model sessions took 0.68 seconds to initialize, including file verification. Four replays of the approved 1024 × 576 take averaged 25–34 ms per candidate image, including PNG loading and preprocessing. Two baselines, seven candidate checks and three prompt encodings took 0.26–0.32 seconds per replay after startup. All scores matched the saved decisions. Each run reused its text embeddings. These measurements cover the matcher only. Measure again on the Modal CPU during the candidate trial.

## Milestone 19 · Review and integration (#125)

The live renderer and diagnostic reports now share one selector. Only the reports compute edge density, entropy and local contrast. Replaying 192 verified frames from the approved reference, the failed ending and the revised canyon reproduced every saved decision, score and evolution step. The Windows Docker validator needed the scene timing module in its build context. An isolated rebuild accepted the example locally and correctly declined it for the current Modal engine.

All 422 tests passed in WSL and from an extracted archive in the offline Linux release test container. This verifies the checkout. The next release still needs a versioned Modal inventory for the scene modules and the CPU matcher, a candidate rehearsal and a comparison against the approved local take.

## Milestone 19.6 · A new viewpoint broke the radial pattern (#125)

The artist approved the revised wolf detail and fractal transformation. The following graphic pattern completely missed the intended cavern. Preserve the approved opening when testing a different ending.

**Change one input.** The transition starts at source frame 40, but the destination prompt first conditions generation at 46. The new branch reused identical PNGs through 45, including the six transition frames. We verified all 64 seeds and the entire plan against the previous take. Only the destination text changed, both for generation and for the CLIP check. The prompt placed the viewer inside one opening, facing outward, with cliffs at the sides and a river leading from the foreground to a distant horizon. The peak remained 0.72 denoise and 0.87 feedback blend. We kept the existing transition and elaboration prompts.

**Result.** A river and horizon appeared on frame 46. The selector settled on frame 49 (12.25 s). The layered walls and pink river survived through frame 63. The view became an open crystal canyon with one prominent sun. The enclosing arch and twin sunset of the intended composition are still missing. Replaying the checks with both versions of the destination text produced the same decisions for each set of images. Both rejected the failed take and selected 49 in the new take. This checks the effect of changing the label on selection. It does not isolate which words mattered.

**Authoring lesson.** When a new setting inherits the previous layout, specify where the viewer stands, what frames the view and what leads the eye into the distance. Try this before increasing transformation strength. Here, a prompt change was enough to recover depth in one seed sequence. We stopped after 18 new local ComfyUI generations. No stronger pulse was tested. RIFE playback verified at 384 frames over 16 seconds, with an eight-second comparison from the same point in both takes.

**Artist review.** The artist approved the revised canyon ending. The [authoring guide](storyboard-authoring.md#compose-the-destination) now explains viewpoint, framing and depth. The public example uses the revised destination text and remains usable without a reference image. The approved take used a private fractal reference for the earlier transition.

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

The failed spiral cue kept naming the wolf. By the time the prompt described only the spiral, the renderer was already reinforcing a wolf. The [scene authoring guide](storyboards.md#guide-a-transformation) now treats `scene` as the view the artist wants to reach. An optional `transition_prompt` describes a connecting image, such as an iris curling into filaments. The existing `elaboration_prompt` describes what moves after arrival. These are artist or authoring-agent choices. The renderer does not rewrite them.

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

New local [scene descriptions](storyboards.md#describe-a-scene-and-let-it-evolve) use generative stabilization by default. The artist supplies a subject and time, optionally a small action within that world. The engine decides when the new composition has arrived, reinforces it as the camera moves and lets it go on the way to the next cue. A longer scene stretches the middle of the motion curve. The opening starts from the first generated image. Later searches can abstain. Exact camera holds and conventional prompt timelines remain available.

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

An optional [elaboration prompt](storyboards.md#let-the-scene-keep-changing) activates the experiment in a local adaptive window. We wrote the prompts for these takes by hand. One described light moving along beaded spiral ridges, the other described river ripples and glints in the cavern. Automatic prompt writing remains a future idea.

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

The [offline comparison](frame-analysis.md#compare-smoother-holds) reused the 19.5.2 adaptive sequence, including its RIFE frames. It changed the rate at which shapes developed while keeping the camera on its planned path. The shorter ramp kept every source image on its tick. The wider ramp eased over half a second and borrowed the final quarter-second of each hold for the release. It preserved the selected frames at 10 and 13 seconds and the first new frames at 12 and 15 seconds.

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

The [experimental setting](storyboards.md#let-the-renderer-choose-when-to-hold) is opt-in for local `chain_flux.py`. All 381 tests passed, including selection, abstention, adjacent windows, conflicting holds and interrupted renders. No release or deployment changed. Artist review is pending.

## Milestone 19.5.1 · Catching a scene as it settles (#125)

The artist preferred the first intricate fractal and a valley where the basalt still had fine stone texture. We knew those preferences going into the study. The [offline search](frame-analysis.md#find-a-frame-to-hold) received two four-second windows from the storyboard at 8 and 12 seconds. It processed verified source PNGs in order, then loaded the artist's notes. Both Medium runs used four source frames per second.

| Crystal Valley | Artist | First ready | Change below peak | Score |
| --- | ---: | ---: | ---: | ---: |
| Fractal | 40 | 40 (10 s) | 20.4% | 76.0 |
| Valley | 50 | 50 (12.5 s) | 21.5% | 83.0 |

Frame 34 had strong texture but only 0.021 layout difference from the preceding wolf view. At 48, the change into the valley was at its peak. Frame 49 cleared the score threshold but change had fallen only 16.5%. Both choices were possible as soon as the frame arrived. The strongest readiness scores came later, at 47 and 56, when the artist had already observed simplification. Waiting for the highest score would have lost the opportunity.

The Fractal Hold control shared the first transition and selected 40. It never cleared the layout threshold during the weaker second transition. Across both windows, changing the required slowdown to 15% produced 40 and 49 on Crystal Valley. At 25% the picks became 41 and 52. Both default matches are close to the cutoff. Two known examples and a shared opening provide limited evidence for other scenes, resolutions or the new feedback blend.

Two hypothetical two-second holds would each replace seven calls after the anchor. Each search used the original sequence. Holding 40 would change the input at 48, so finding 50 again is an open question for recursive testing. There was no generation or change to rendering behavior.

## From a scene idea to an editable storyboard

The owner found the explicit hold subtle but useful. The earlier guarded blend also changed which structures survived. Keeping a ring of round stones around an opening mattered more than a general increase in sharpness. That gives us a better question for the artist when revising a take. Which feature should survive the next change?

The owner wants to describe scenes and musical moments, then tweak a draft. The [authoring guide](storyboard-authoring.md) asks the agent to connect scenes through a shared feature, give a new scene time to register, and propose a specific action within it before moving on. A musical arrival can need a lead-in. The scene plan makes that distinction visible before the agent translates it into ordinary timeline entries.

A future skill can guide that conversation using the same guide, ask for missing inputs, and revisit favorite frames after a preview. We kept a single storyboard format and added an [eight-bar example](examples/wolf-valley-forest.json). The offline checks verified the bundle and cue timing, including 53 FLUX calls in the plan and three post effects. The example has not been rendered.

## Milestone 19.4 · Giving a composition time on screen (#125)

The owner identified an important result in the recursive comparison. The small round stones around the inner rim persisted longer with guarded blending. In the original blend they had quickly given way to ribs. Blending changed the structures FLUX continued to develop as well as their sharpness. That observation prompted the decision to make guarded choice the default for new partial blends, without adding another storyboard setting. A direct replay of all 24 saved ComfyUI returns matched every input and output of the approved guarded trial pixel for pixel. Existing checkpoint resumes keep their starting algorithm. Published releases are unchanged.

A [camera hold](storyboards.md#hold-a-scene-while-the-camera-moves) gives the author control over how long a chosen scene remains on screen. Each view samples the same anchor with cumulative camera motion. The starter can appear immediately at time zero. A generated anchor is the normal output of its cue and counts toward the hold. The timeline keeps moving in both cases. The release receives the last held view.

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

Take guarded choice forward as a candidate for a short matched recursive comparison. Include the current blend as a control. Monitor motion, halos and noise as well as detail. Each [offline replay](frame-analysis.md#replay-blending-offline) sees the real baseline's previous frame. Increased frame change includes legitimate motion and extra contrast. The measurements cannot establish long-term retention or visible flicker. There is no change to engine behavior or checkpoints.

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

We verified 240 source PNGs across the two Low and two Medium wolf runs. The first mismatches were at #16 (4 s, Redux) and #48 (12 s, stronger valley cue). The [offline viewer](frame-analysis.md) separates manually selected moments from suggestions based on local peaks in two texture bands.

In the revised Medium run the owner selected #0, #40 and #50. The first rule suggested #0, #34 and #40. The earlier Medium run produced the same suggestions despite its different ending. Frame 50 had stronger medium-scale detail than 51 (3.63 versus 3.41), while 51 had slightly more fine detail (0.82 versus 0.80). The largest camera-compensated change was at 48. That locates the transition, but the owner preferred a composition two frames later.

Keep this baseline as a diagnostic. A rule that locks onto the first texture peak could hold the wrong scene. Compare short windows after deliberate changes and test on other material before automating selection. The offline peak rule uses later frames, so a live controller would need buffering or a causal alternative.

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

## Removing the remaining AE integration

We removed the trial task records, policies and agent-specific checks so a future adoption can start fresh. Git history retains the experiment. The preview fixture now lives with the tests. Provisioning and rendering still use both model inventories, now in `deploy/models/`. We kept the Redux path inside the image because published releases identify files by path and hash.


## Retiring the autonomous-engineering trial workflows

We removed Engineering intake, Review engineering plans and Project operation from the visualizer after pausing AE development. The last workflow ran a simulated preview for AE drafts. The offline preview and policy checks are still available locally. The three independent Modal workflows remain unchanged, including Render with released engine for checking a release candidate. The shared concurrency group keeps those operations serialized.

The installation record and caller pins remain in Git history. This cleanup leaves model inventories, historical task evidence, credentials, release bindings and private Modal data untouched.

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

## Milestone 17 (#111) - V3 candidate registered

[Deploy Engine run 4](https://github.com/bmantoni/thematic-evolution-ai-video-generator/actions/runs/51044588862) built and rehearsed the candidate from reviewed main `5958471b6314712b6b744e5865d77cf4b4b82201`. The published context digest matched the locally staged files. Registry commit `2c642300fa41e9b2f7b11be66a020b00e71bacea` added release `fa68b1f974611f53514bca054d20e5697b3698b84ed1b1c69e83570cedcd39c9` while retaining the V2 default, both previous releases and all four earlier render pins.

The CLI resolved that explicit release for the unified 30-second storyboard and validated 120 source frames, 720 output frames and eight finishing effects. The following live trial used the explicit release ID on one L40S without retries. Generation and packaging took 1,781.291 seconds compared with 1,942.109 in the approved development run. Timing varies across runs. All 120 source PNGs matched byte for byte. The CLI applied eight post effects automatically. FFmpeg decoded both 1536 x 864 exports at 24 FPS and matched all 720 frames and timestamps in each to the corresponding approved export. V2 remains default pending promotion approval.

The rehearsal used GitHub environment credentials. Private uploads from the CLI require an independent, current Modal login on the laptop. Keep V2 as default until the owner reviews the candidate video. To restore V2 after promotion, use Deploy Engine with its retained release ID `73d0df78abdc273eac37ab8c1f7f732741bf76d219761f6e8fcbc970569f0720` and a reviewed main commit.

## Milestone 16 (#110) - One storyboard for both targets

Manual splitting of the approved render risked losing feedback pulses or post effects. The CLI now passes the complete validated storyboard to the renderer and reuses the existing stage scheduler when finishing locally. Local mode skips Git and Modal entirely. The Windows launcher only forwards arguments.

Both dry runs accepted the same bundle. The 120 planned frame records matched the original local plan and all eight post effects matched the approved export schedule. Applying the effects to a copy of the previous clean video reproduced the decoded pixels of all 720 frames. A simulated ComfyUI smoke test exercised local generation and both exports. No new model inference or live release deployment was performed.

## Milestone 15 (#109) - Select the engine once

The successful creative trial used the V2 runtime plus a local renderer. Treating that combination as a released engine would make a render depend on uncommitted edits. Custom jobs now resolve the registered image before upload and use its renderer. Only explicit development jobs overlay checkout code. The existing V2 default rejected a private bundle before upload as expected. A live release trial awaits a compatible candidate in #111.

## 2026-12-21 - Native render with the original creative timing

Compared every generation setting in the first 120 saved local plan entries with the cloud dry run before launch. All matched, including randomized seeds, pre-Flux color pulses and reference hashes. The starter was a new native 1536 x 864 image, so the composition differed. A separately looked-up Modal app lets the sandbox run independently of its log monitor. A disconnected monitor must not trigger another paid job. The interruption path was tested with mocks.

One L40S run took 1,980.3 seconds including startup and shutdown, with no retry. All 120 frame hashes checked out. Local RIFE and FFmpeg produced 720 frames at 24 FPS. Eight post effects were applied in a separate export. Both exports decoded for exactly 30 seconds. Sampled frames stayed coherent through both reference changes. The last 0.46 seconds include the start of the next scene and a strong bloom pulse. The owner approved this result and observed improved detail. More comparisons are needed.


## December 21, 2026 · Rendering from a laptop on a Modal L40S

[Draft #108](https://github.com/bmantoni/thematic-evolution-ai-video-generator/pull/108) connects one owner command to a real GPU. The private checker captured the storyboard and images on the laptop. The client verified the uploaded bytes, mounted the input and model Volumes read-only, and started network-isolated ComfyUI. The existing V2 image supplied the GPU runtime. An allowlisted snapshot supplied the current resolution-aware renderer. This left the default release and packaged GitHub workflow unchanged.

We chose a direct CLI for this first run. The signed-in owner already has the input files and local RIFE installation. GitHub never needs the media or a copy of the owner's Modal token. The workspace retains private inputs and generated frames. Retrieval can repeat without another GPU. Resuming an interrupted GPU generation remains a separate capability.

The one approved native run completed without a retry. We retrieved all 120 source images and checked their hashes. The laptop ran RIFE and encoded H.264. FFprobe checked the resolution, cadence and duration, and FFmpeg decoded all 720 frames at 1536 × 864 and 24 FPS for exactly 30 seconds. The final file was 15,475,700 bytes. The owner rejected the visual result. A matched lower-resolution comparison remains pending.

White speckles appear by source frame 10 (2.5 seconds) and spread into streaks before the first reference at 7.5 seconds. The artifacts are already present before RIFE. Extending the four-frame test preserved the same noise seed across all 120 frames. Repeating the same noise during recursive zoom is the leading hypothesis. The six-second diagnostic changed only the seed schedule over the shared opening. Its 24 planned seeds matched the local luminance run. The client lost connectivity and the sandbox exited with status 137 after starting frame 23. We recovered 22 PNGs from the private volume and finished 5.5 seconds locally (132 decoded frames at 24 FPS). The randomized frames stayed clean at 2.5 and 5.25 seconds where the fixed seed produced severe artifacts. This supports changing seeds for recursive generation. The diagnostic ended before reference conditioning began. No GPU retry ran.

| Measurement | Native run |
| --- | ---: |
| Generation through frame packaging | 32 min 51 s |
| Sandbox request through shutdown | 33 min 14 s |
| Local request file to completed MP4 | About 34 min 19 s |
| Source-frame interval after startup, frames 2–119 | 16.20 s |

The sandbox was limited to 60 minutes. We did not retrieve a final invoice. Elapsed time includes overhead and does not establish billed cost.

### How much did higher resolution cost in time and VRAM?

The native run used 1536 × 864, 20 Euler steps, 4 generated FPS and a 30-second timeline. The two middle quarters used different Redux references. The first and final quarters had no active reference. We timed successive frame starts, including the previous result download from ComfyUI, feedback, checkpointing and submission of the next frame. The first interval was 33.6 seconds.

| Segment | Mean seconds per generated frame |
| --- | ---: |
| No reference, frames 2–30 | 15.13 |
| First Redux reference, frames 31–60 | 17.21 |
| Second Redux reference, frames 61–90 | 17.19 |
| No reference, frames 91–119 | 15.20 |

We sampled device-wide `nvidia-smi` usage 55 times about one second apart in each of two windows on the same L40S. Available device memory was 46,068 MiB. A sampled maximum can miss a brief peak. Allocations include caches and other GPU processes.

| Sample window | VRAM range | Mean VRAM | Mean GPU utilization |
| --- | ---: | ---: | ---: |
| Second reference active | 21.0–25.1 GiB | 22.3 GiB | 79.9% |
| After clearing references | 21.0–22.6 GiB | 21.5 GiB | 77.3% |

The [earlier matched run](https://github.com/bmantoni/thematic-evolution-ai-video-generator/actions/runs/49775510174) used 1024 × 576. Frames 2–20 averaged 25.9 seconds on the laptop and 7.1 seconds on Modal. The laptop reports 12,227 MiB of dedicated VRAM. The new run has 2.25 times the pixels and a different storyboard, engine and feedback settings. The old benchmark did not record peak memory. We cannot isolate resolution cost, predict the laptop's native runtime or infer minimum VRAM from these samples. A controlled comparison would use the same current engine, inputs and timeline at both resolutions.

## December 21, 2026 · Issue #103 offline private dispatch

The accepted Step 12 milestone 1–4 receipts record successful `sources`, `timing`, `regression` and `editable-tests` checks. Synthetic dispatch tests cover owner authorization, default release pinning through a change of default, explicit release selection, independent resume evidence, lost allowance state and rejection of changed or corrupt selections before worker execution. They also exercise sanitized completion, missing or invalid video and exhaustion without automatic retry.

The existing release entry point can bind and render a private request with injected dependencies. A key limitation emerged at the boundary between jobs. The offline context keeps the upload mapping, pending approval binding, registry, checkpoint evidence and allowance state within one session. Separate hosted runs need durable private state and a trusted worker adapter before an earlier upload can be selected or resumed reliably.

These receipts establish offline behavior only. Protected workflow and environment changes, provider integration, real billing and shutdown checks, private delivery and owner visual review remain outstanding. No live render or spending is implied.

## December 21, 2026 · Shared limits across render attempts

[Step 11](https://github.com/bmantoni/thematic-evolution-ai-video-generator/pull/100) extended existing timeout handling after the owner pointed out that packaged jobs already had limits. Resetting those limits on each resume would let one job exceed its allowance. The offline worker now carries usage across attempts and excludes restored frames from generation speed. A decoded video check catches errors that a successful worker exit alone would miss.

AE verified the first three milestones with synthetic data. A change to main during the documentation milestone stopped publication, so the documentation returned through the local handoff. Live billing, shutdown and visual quality remain untested.

## December 20, 2026 · Issue #97 private render CPU handoff

The accepted Step 10 milestone 1 and 2 receipts record successful `sources`, `timing`, `regression` and `editable-tests` checks for stored snapshot validation and checkpoint continuation. The synthetic worker receives validated bytes after temporary staging ends. Continuations bind the original job independently of the current default and require a trusted source inventory digest. The packaged renderer retains its existing checkpoint flow. These offline results establish no hosted execution, GPU performance or visual outcome. Step 11 owns execution limits and video checks.

## December 20, 2026 · Recovering a private transfer worker

[PR #93](https://github.com/bmantoni/thematic-evolution-ai-video-generator/pull/93) verified the first three milestones offline. The fourth worker stopped before verification when AE mistook a function call for a credential. No cleanup edits reached the draft. The standard AE upgrade adds a recovery notice and an owner-controlled retry. The policy accepts the previous main revision `b61fc5f` so AE can authenticate the first three receipts. A recovered checkpoint does not prove cleanup or Windows behavior. Both still require verification.

## December 19, 2026 · Issue #69 review convergence and milestones 6–7

[PR #72](https://github.com/bmantoni/thematic-evolution-ai-video-generator/pull/72) merged at `ab041c4` after three owner-assisted corrections. AE reconstructed each local commit on a separate branch, ran its four verification checks, published the verified edits and used one independent review call. No implementation model call was charged for the handoffs. The follow-up reviews exposed a legacy checkpoint regression, musical duration rounding and a reference selected too late to affect a generated frame. The [last review](https://github.com/bmantoni/thematic-evolution-ai-video-generator/pull/72#issuecomment-7867821931) confirmed the fixes through milestone 5. No findings needed an owner override.

For milestone 6, the owner authorized the public baseline operation before merge. The [preview](https://github.com/bmantoni/thematic-evolution-ai-video-generator/actions/runs/50492661739) bound main `0fe3d6e` and draft `f031a4a`. The [operation](https://github.com/bmantoni/thematic-evolution-ai-video-generator/actions/runs/50492812987) verified input integrity, four recursive steps with simulated inference and a one-second H.264 preview with 24 decoded frames at 1024 × 576. Independent verification recorded [the receipt](https://github.com/bmantoni/thematic-evolution-ai-video-generator/blob/operations/issue-69/check-recursive-preview-candidate-feaf44ac389c6f40c7084ac70348adebb12e4d9de4e1fe9635c8706cfda5f93c/.autonomous/tasks/owner-bmantoni/repo-thematic-evolution-ai-video-generator/issue-69/operations/check-recursive-preview.json) on a separate branch. No private media, GPU, deployment or release promotion was involved.

Milestone 7 compares the remaining proposed work with the verification policy. Of 20 distinct paths in milestones 8–13, five were already listed and 14 more can be proposed as exact paths. The remaining workflow requires an owner-managed change. The [coverage table](https://github.com/bmantoni/thematic-evolution-ai-video-generator/blob/d105bd167b5bf7d9a3e7238071b8196d4101e539/docs/project-context.md#release-and-modal-verification) explains the split. The policy proposal adds no live authority.

The Windows suite passed 176 tests with 14 platform skips. The registry race passed with local Git access to temporary repositories. The extended runner separately passed 44 release, packaging and simulated provider cases with Git removed from the executable search path. The existing Linux-only input tests still cause the strict runner to fail on Windows, as designed. Hosted Linux verification of this expanded policy is pending.

### December 20 follow-up on #69, step 9

[PR #93](https://github.com/bmantoni/thematic-evolution-ai-video-generator/pull/93) assumes one owner using private local folders without concurrent writers. Windows file identity comparisons across different APIs broke ordinary uploads. We switched to Python filesystem calls and kept checks for reparse points, unexpected changes and overwrite attempts. The Docker image also needed the workflow template and the smoke storyboard needed a generation setting.

The [PowerShell walkthrough](rendering.md) checks Windows links before a read-only mount. The optional Python session sends captured bytes over stdin. Both passed synthetic Windows and Docker Desktop checks, including junction rejection. The Docker shortcut now checks NTFS link counts before mounting because hard links lack the reparse attribute. Windows symlink creation was unavailable. Retrieval, overwrite protection, preview and confirmed cleanup passed with simulated storage. No live upload or render occurred.

## December 18, 2026 · Issue #69 offline sizing and private bundles

The accepted milestone receipts record `sources`, `timing` and `regression` for milestones 1–4, with `editable-tests` also recorded for milestones 2–4. The work introduced optional storyboard sizing, bounded private input snapshots, recursive size and checkpoint checks, and matched offline render fixtures.

Milestone 4 receipt `223d5949d5dd6aa9ef7e4512bb9c3f6879aeb9eeb12232c9b6a0c698bc025a01` covers `tests/test_offline_inputs.py` and `tests/test_offline_render.py`. The fixtures use a synthetic native starter, reject changed payloads and a rehashed resolution change under the original manifest pin, and exercise both 1024 × 576 and 1536 × 864. They check 120 generation uploads at the selected size and 720 decoded H.264 frames with matching dimensions and timestamps at 24 FPS over 30 seconds. Inference and interpolation are simulated. The offline environment uses Python 3.12 on Linux with Pillow, NumPy, headless OpenCV, FFmpeg/libx264 and FFprobe.

This entry summarizes earlier accepted evidence. The documentation milestone adds no new test run or GPU measurement. The [experiment estimates](rendering-internals.md#proposed-l40s-comparison) extrapolate from the earlier 20-frame L40S benchmark. Native-resolution throughput, memory fit, interpolation cost and creative quality remain unmeasured.

The owner reported workflow cleanup complete and applied the autonomous label. AE planning hands off for owner review before implementation. The private Volume design and paid experiment bounds still require review and explicit live authorization. No dispatch, promotion or publication is recorded here. Visual acceptance remains pending.

## December 17, 2026 · Adopting the standard AE workflows

[Increment 8.1](https://github.com/bmantoni/autonomous-engineering/issues/73) prepares the project for #69 without prescribing its milestones. The installer recognized both existing callers at fb7552e, recorded them and upgraded them together to 4d0adda. Trusted checks validate timing and release compatibility without the desktop dependencies. The project also declares a separately approved local rehearsal. It accepts no private files and reserves no provider spend. Live rendering retains its existing owner-only workflow.

The project adapters reproduced the public fixture with four simulated steps and 24 decoded H.264 frames at 1024×576. The verifier rejected a changed report. All 122 local tests passed with a shorter Windows temporary path and permission for the local Git concurrency test. The lightweight checks also passed without site packages. Hosted execution, artifact transfer, model behavior and live GPU results are still unverified for this adoption. No label was applied.

### December 19 follow-up · Offline test diagnostics

The second automated correction for issue #69 failed in a new interpolation test. Its temporary executable was incompatible with the offline sandbox. The original receipt did not capture the exception type. The trusted test runner now reports a bounded exception category and the test line when available. A local fixture verifies that paths and assertion data stay out of the public report.

### December 19 follow-up - Offline packaging and Windows adoption

Review of #72 caught two integration gaps outside the worker's editable paths. The offline image needs the resolution helper and video decoder. Importing the decoder no longer loads deployment code. A smoke test stages just the image inputs so the surrounding checkout cannot mask missing files. The local adoption test now separates Linux-only verification from portable checks. The trusted runner still rejects any skipped test.

## December 15, 2026 · From manual approval to optional standing planning

[Draft #40](https://github.com/bmantoni/thematic-evolution-ai-video-generator/pull/40) received a 15-milestone proposal after manual authorization. The updated caller can use an expiring allowance for subsequent owner-labeled issues. Cross-issue limits were tested locally in the framework. Live automatic planning remains unverified.

Retrospective through 2026-11-29. This is research and editorial source material, not a finished article. Early entries reconstruct discussions and reported local experiments; exact run dates, timings and visual evidence should be checked against original artifacts before publication.

## 1. Creative objective

Build continuous psychedelic visuals that can evolve alongside electronic music: gradual changes in geometry, texture, palette and thematic content, with deliberate control of camera motion and transformation velocity. The goal is not simply to concatenate generated clips, but to make visual evolution programmable. Local inference is part of the experimental approach.

## 2. First approach: generative video

Initial work used ComfyUI and WAN video generation, including WAN 2.2 Fun Camera 14B with FP8 weights. A Python orchestration script (chain_wan_v3.py in the experimental environment) chained the final frame of one clip into the next, with storyboard-driven prompts and camera controls.

Reported observations:
- Short clips were feasible; a 300-frame attempt exceeded available GPU memory in an early configuration.
- Smaller models exhibited camera jitter; the camera-conditioned model improved motion.
- Chained sequences reached approximately one minute, but progressive blur and loss of structural detail became problematic.
- Upscaling improved apparent sharpness and remains useful as a postprocessing option, but was not established as a cure for accumulated generative drift.

**Design decision:** investigate whether camera motion and thematic transformation can be separated rather than asking a video model to solve both simultaneously.

**Blog evidence to recover:** original short clips, a later degraded segment, camera-conditioned comparison, and before/after upscaling.

## 3. Pivot: recursive image-to-image

Instead of generating whole video segments, use FLUX image-to-image to evolve individual frames. Apply deterministic zoom and rotation before inference, then feed the processed result into the next iteration. The storyboard specifies prompts and transformation parameters over time.

Early prototype: chain_flux_v2.py, ComfyUI FLUX API workflow, FP8 runtime model weights, Pillow transforms, 4 generated frames per second. A higher playback frame rate is a separate postprocessing concern.

**Hypothesis:** controlling geometry explicitly may make motion more predictable while preserving generative freedom in texture and structure.

## 4. Failure: runaway feedback

Early recursive runs drifted toward chaotic colors and accumulated artifacts; one preview reportedly became rainbow-like around frame 12. Fixed seeds and even low denoise (approximately 0.15 in one test without zoom) did not eliminate the problem.

The key realization was that small per-frame changes are repeatedly fed back into the system. Stability is a property of the entire recursive loop, not merely of a single img2img operation.

**Blog evidence to recover:** representative early, middle and late frames; exact storyboard and seed settings if retained. Do not present a causal diagnosis as experimentally isolated unless a controlled comparison supports it.

## 5. Stabilizing the loop

Experiments introduced deterministic camera transforms, pixel feedback blending and statistical chroma matching against a reference image.

A successful reported baseline:
- Zoom: 1.015 per generated frame
- Rotation: 0
- Denoise: 0.30
- Feedback blend: 0.50
- Color coherence: 0.80
- Seed mode: random
- Generation rate: 4 FPS

The user reported smooth zoom and substantially improved visual stability, without conspicuous blending. The tradeoff was insufficient thematic evolution at these conservative settings.

Feedback blending limits how much of each newly generated image enters the next iteration. Color coherence constrains chromatic drift without imposing a pixel-by-pixel geometry constraint. The current README describes YCbCr chroma histogram matching and the precise blend convention.

**Blog evidence to recover:** unstable versus stable sequences; matched contact sheets; parameter JSON. The baseline is an observed configuration, not a universal optimum.

## 6. From stability to deliberate evolution

The next experiments varied denoise, feedback blend, color coherence and prompts over a timeline: begin with a stable visual, increase transformation strength for a thematic transition, then stabilize again. A proposed 25-second experiment included stronger denoise values around 0.55 and 0.65 and reduced coherence during transitions. Exact executed settings require artifact verification.

On November 28, a roughly 25-second local result was reported as successful, with changing transformation velocity and theme. This supports the storyboard approach qualitatively; no formal stability metric or long-duration benchmark has yet been established.

A further design requirement emerged: after a successful palette transition, the reference itself should be reset so the new theme can stabilize rather than being pulled toward the original palette. The current repository README documents one-shot current/original reference events.

**Blog evidence to recover:** the 25-second render, timeline, representative frames before/during/after transition, and any palette-reference comparisons.

## 7. Hardware and iteration cost

Local experimentation exposed VRAM pressure and possible offloading costs. Laptop monitoring also showed thermal throttling during long jobs; raising the rear of the laptop improved the observed thermal behavior. No controlled end-to-end speedup measurement is recorded here.

This is a secondary story about making local generative research practical. Avoid attributing all slowdowns to VRAM or thermals without measurements.

## 8. Current checkpoint

The repository README identifies chain_flux_v3.py as the pre-V1 baseline. Stable zoom and controlled thematic transitions have been demonstrated in local experiments. The preview uses repeated frames at the output rate, not neural interpolation. RIFE interpolation, longer-duration validation and checkpoint/resume remain planned.

## 9. Publishing angle

Working title: *Beyond Text-to-Video: Building a Recursive AI Engine for Psychedelic Visuals*.

The strongest narrative is the evolution of the problem-solving approach: a seemingly natural video-model solution, an unexpected failure mode, a change in abstraction, then the engineering of a controllable feedback system. AI collaboration is part of the method, not a substitute for creative direction or experimental judgment.

Use authentic experiment media rather than illustrative substitutes in the finished article. Retain failures as well as successes. A future capture utility should produce contact sheets, compact looping MP4s/GIFs, parameter manifests and observations for selected runs.

## Ongoing entry template

- Date / experiment identifier:
- Question or hypothesis:
- Configuration / commit / storyboard:
- Observations:
- Interpretation and uncertainty:
- Decision / next experiment:
- Media paths and publication suitability:
- Blog relevance:


## 10. 2026-11-30 — From semantic instability to adaptive denoise envelopes

RIFE interpolation is now reported working locally, including integration into the recursive renderer. A 25-second benchmark (4 generated FPS, 24 playback FPS) was recovered from plan.json and rerendered with almost identical imagery. The deterministic random seed sequence uses base seed 12345.

| Seconds | Denoise | Feedback blend | Color coherence |
|---|---:|---:|---:|
| 0–5 | .30 | .50 | .80 |
| 5–10 | .55 | .70 | .50 |
| 10–15 | .65 | .80 | .20 |
| 15–20 | .68 | .70 | .70 |
| 20–22 | .80 | .65 | .80 |
| 22–25 | .30 | .50 | .80 |

At frame 80 the color reference resets to current. The user observed organic textures emerging at frames 81–82, followed by competing interpretations at 83–87. Frame 88 begins the low-denoise consolidation. RIFE retiming of frames 79–88 at normal, half and quarter speed did not eliminate the uncertain wobble; the slowest was smoother but still semantically unstable. This suggests a semantic rather than purely motion problem, not a measured universal threshold.

A controlled follow-up retained frames 0–82's parameters and changed only denoise at frames 83–87 to .654, .550, .477, .425, .388 (exponential decay toward .30 with .5-second half-life). The user reported brief oscillation followed by stabilization, with the intended effect. Moderate evolution at 5–15s and more aggressive but smooth evolution at 15–20s motivated an intensity-dependent decay law.

### Proposed adaptive denoise envelope

Let d be requested denoise, b baseline, c threshold, k decay rate, p exponent, h peak hold in seconds, t elapsed seconds from the first generated frame of an explicit denoise event.

    lambda(d) = k * (max(0, d-c)/(1-c))^p
    effective(d,t) = b + (d-b)*exp(-lambda(d)*max(0,t-h))

Requests at or below c remain unchanged. Defaults for the first prototype: b=.30, c=.65, k=6, p=2, h=.50. At 4 FPS the hold preserves three peak samples including the trigger. Explicit denoise events retrigger; prompt-only events do not. This is an open-loop heuristic, not feedback from measured visual change. The defaults also reduce .68 to about .615 by frame 79, so the adaptive experiment is not an isolated reproduction of the successful three-frame decay.

Implementation direction: optional adaptive_denoise storyboard object, requested and effective values in plan.json, preserve old behavior when disabled, archive storyboard with each render. No new model or dependency. Visual validation of generalized envelope remains pending.

### Blog evidence

Preserve recovered benchmark storyboard and plan, three-frame decay storyboard, original frames 79–88 and corresponding decay frames, RIFE retiming comparisons, and a screenshot of the interactive simulation in the conversation (user adjusted requested peak to .82; other controls .30/.65/6/2/.50). Capture the actual UI manually; a recreated curve plot is a separate explanatory asset, not a screenshot. Include the formula and distinguish observations from hypotheses. The central story is the separation of creative intent from temporal regulation, informed by a failed interpolation experiment and successful controlled decay.

### 2026-12-01 — First adaptive V4 render

User reports smooth evolution at 15–20s, reduced but not eliminated oscillation at 20s, and excellent novel detailed organic imagery aligned with the prompt. The supplied contact sheet of frames 79–83 shows a transition from ornamental radial geometry to volumetric organic tendrils. The palette remains broadly similar. This provisionally validates the adaptive envelope on one starter, not across arbitrary imagery. Freeze the tested V4 baseline; next test a different starter and independently compare color coherence settings while holding seed, prompts and envelope fixed. Preserve the contact sheet for the blog. The current-reference reset at frame 80 reinforces the preceding palette; chroma matching is not a guarantee of exact hue or spatial color correspondence.

## 11. 2026-12-02 — Camera pan and starter generalization

V5 adds persistent pan_x and pan_y to the affine camera transform, expressed as fractions of source width and height per generated frame (positive right/down, negative left/up). Zero preserves centered behavior. The user reports that pan works perfectly in the initial local test. Prototype example: zoom 1.015, rotation 0, pan_y -.005. The nominal zero-rotation margin is (1 - 1/zoom)/2; beyond it reflected padding supplies boundary pixels, not true outpainting. Whether FLUX can convincingly reinterpret these regions or accumulates artifacts remains unknown. Do not infer that the initial successful test validates boundary exposure.

New starter experiments are underway, including a human face. Faces provide recognizable anatomy against which to judge structural continuity, but no results have yet been reported. Retain starter, archived storyboard, plan, representative frames and observations for each test. Compare palette control independently where possible. See #8 and #14. Source integration remains a separate task from local validation.

## 12. 2026-12-03 — Facial semantic persistence and geometric prompting

User tested a dark crystalline human face as a new starter. Early runs preserved facial anatomy while changing surface materials, and generated additional faces within dark regions. A faster zoom experiment progressively darkened and lost useful detail; final settings included zoom 1.3 per generated frame, denoise 0.3 and blend 0.5. Excessive magnification, shadow-oriented prompts and unconstrained luminance are plausible contributors, not isolated causes.

A subsequent experiment used explicit geometric transformation language (facial contours unfolding into nested spirals, cheekbones branching into crystalline architecture, eye sockets expanding into recursive tunnels), rather than repeatedly describing a woman with unusual skin. Suggested settings were denoise 0.82, blend 0.85, coherence 0.3, zoom 1.025, pan_y 0, with adaptive denoise enabled. The user confirmed that the revised approach freed the model from repeatedly generating faces and produced fascinating detailed geometries. Exact executed settings and source frames should be archived locally; the suggested settings are not independently verified as executed.

Observation: distinguish textural, geometric and semantic evolution. Prompt direction and recursive adoption controls together can overcome subject persistence in at least this case. The user considers the engine successful across human and fractal starters. Palette-control isolation remains unverified. Next milestone: a roughly five-minute visual piece for an original completed music track; checkpoint/resume and long-duration validation should precede a costly full render.


## 13. 2026-12-04 — Checkpoint and resume before the five-minute render

The user reported validating controlled thematic evolution, facial geometry transformation, and a music-synchronized 30-second prototype with V5. The next target is a five-minute piece at 4 generated FPS, or about 1,200 generated frames.

V5 now checkpoints each generated frame with a checksum and records the effective run configuration. Resume validates the frame sequence and restores the recursive input and active palette reference. The per-frame plan supplies the original seed, effective storyboard parameters and adaptive denoise envelope at the resume point. A verified staged frame can be published after interruption. A damaged final frame is retained for inspection and regenerated. An interior gap stops recovery to preserve dependent output. Interpolation can be retried from verified generated frames in a fresh output location.

Verification on Windows: all seven automated tests passed with deterministic simulated ComfyUI responses. Resumed PNGs and sampler inputs matched the uninterrupted render across six interruption points around palette and timeline changes. Other cases covered interruption before publication, a corrupted final frame, an interior gap or corruption, configuration mismatch, existing-output protection, and failed RIFE or FFmpeg attempts. The installed RIFE and FFmpeg also processed eight synthetic checkpointed frames, and ffprobe confirmed a 48-frame, 24 FPS MP4.

The automated comparison used simulated generation. ComfyUI did not respond on port 8188 during the run, so live FLUX recovery and the full five-minute render remain pending. Tracking issue: #5.

## 13. 2026-12-05 — Separating world-building from musical expression

The first five-minute luminous seed render was artistically successful. A second render with revised generative transition timings was less compelling and not precisely synchronized; recursive path dependence means early changes alter later imagery. The project pivoted to independent post-render modulation at 24 FPS, using the 134 BPM grid (Ableton export starts at zero). The standalone modulate_video.py and music_modulation.json prototype applies recurring 4/8/16-bar HSV color impulses to the existing interpolated MP4 without regenerating FLUX frames. User reports a massive improvement, natural-looking color shifts rather than an obvious filter, and approximately 95% of the desired result. The first pulse near seven seconds is more jarring. Preserve original and modulated videos, exact configuration and representative clips for a follow-up blog post. Source integration and independent code verification remain pending.

Next experiment: a custom crescendo envelope beginning bar 125 (222.08955 s), peaking bar 129 (229.25373 s), and provisionally releasing by bar 133 (236.41791 s). Ramp brightness and saturation, avoid excessive clipping, and consider suppressing recurring pulses during this interval. This is proposed, not yet validated. The architectural insight is that musical expression can be iterated independently of expensive path-dependent world generation.


### Bloom crescendo and highlight persistence

The gradual brightness and saturation ramp was not perceptually effective in the first test. Bloom gave the climax a more distinct visual shape by spreading bright areas into a soft, colored glow. At peak bloom, a scene change abruptly moved the brightest areas. Carrying forward only the glow let the outgoing highlights briefly bleed into the incoming scene while the cut itself stayed sharp. A three-frame half-life was too subtle in playback. The approved version uses a nine-frame half-life at 24 FPS (0.375 seconds) and lets the brightest areas hold their glow briefly before fading.

The approved `music_modulation_bloom.json` combines the existing color modulation with a strength-21 bloom pulse. At 134 BPM, it begins at bar 125 (3:42.09), peaks at bar 129 (3:49.25), and releases by bar 133 (3:56.42). The user approved the full 5:01 export with the mastered audio. FFprobe confirmed that it preserved all 7,224 frames at 24 FPS and included a full-duration audio stream.

Two creative lessons from playback:

- **Separate visual evolution from musical modulation.** The original render fixes the creative evolution, including the geometry and imagery that emerged through recursive generation. Applying musical accents in post lets us refine timing, color, and the climax without risking that evolution on a rerender.
- **Subtle color changes can make the image feel responsive to music.** The recurring bar-aligned shifts were perceptible as musical accents while still looking natural within the scene. The stronger bloom served a different purpose at the climax, where a pronounced change was wanted.

Tracking issue: #17.


## 14. 2026-12-06 — One musical storyboard, independent render stages

The V2 storyboard brings musical and generative intent onto one clock. A single timeline entry can change the recursive render at generation FPS and schedule an effect at playback FPS. Explicit seconds remain useful for reproducing the first production. The unified production example retains the original second-based generation events and the approved 134 BPM modulation schedule.

The first unified-format demo spans 17 bars at 134 BPM. Its plan contains 122 generated frames at 4 FPS and seven scheduled post-effects. Automated tests compare legacy and unified effect schedules and bloom output, exercise full-pipeline routing with simulated ComfyUI, and run real FFmpeg modulation-only with provenance and double-modulation checks. The user rendered and reviewed the demo with audio and confirmed that the visuals lined up with the musical grid and looked great. Tracking issue: #18.


## 15. 2026-12-06 — Eased camera movement

The camera planner now supports a shared opt-in ease-in-out duration for zoom, pan, and rotation in seconds or beats. Zoom follows a multiplicative ramp. Larger changes cover more ground over the same duration. Existing storyboard plans were identical before and after the change.

The user approved an 88-second, 49-bar carbon-fiber portrait-to-architecture render at 134 BPM. The run used an eight-beat camera transition, 768 × 768 resolution, 12 sampling steps, and 352 generated frames. RIFE produced 2,112 frames at 24 FPS, and the final export included the mastered audio and musical effects. The camera eased to a stop in the final section. The slower initial 1024-pixel attempt was stopped and its completed frames were retained. The repository includes a separate 16-second demo. The README shows how to run it with a tracked starter.

This playback review validates the camera-only work in #7. General-purpose ramps for denoise, feedback blend, and color coherence remain outside this implementation.


## 16. 2026-12-12 — Color pulses before FLUX (#21)

A unified storyboard can route hue and saturation pulses to the FLUX input. The ordinary feedback blend uses the untinted camera image. Chroma coherence still uses the chosen reference. The current experiment uses the same HSV calculation for both stages and does not change the prompts between branches.

The first comparison covered eight bars at 134 BPM and used a 384-pixel carbon-fiber portrait, 3 generated FPS, random base seed 210134, denoise 0.36, feedback blend 0.65, and color coherence 0.45 with the starter as the current reference. The hue +28° and saturation +0.35 pulses shared a one-beat attack and four-beat decay at bar 3. Both runs produced 43 generated frames. All 12 frames before the first nonzero pre-FLUX input were pixel-identical, and the resolved plans differed only in the pre-FLUX pulse coefficients. Each sequence was interpolated to 344 frames at 24 FPS for the synchronized comparison.

At 4.33 seconds both branches show bluer highlights. The post-render branch also shifts the warm point lights toward yellow, while some of those lights stay orange in the pre-FLUX branch. By 7 and 12 seconds the post-render branch is close to the unmodulated baseline. The pre-FLUX branch has different rim highlights and background lines at 7 seconds and a reddish cheek reflection at 12 seconds. Its mean absolute pixelwise chroma difference from the baseline was 1.50 and 1.92 levels at those two times, versus 0.36 and 0.31 in the post-render branch. This metric includes changes to scene structure and encoding differences. It does not isolate palette change. The pulse ended, but the recursive image sequence did not return to the baseline. Whether this persistence reads as more natural or as less controlled awaits playback review.

Exact configs, generated frame plans, timing observations, the synchronized video, and the contact sheet are in the local pre-flux-color-study workspace. Weighted post-render pulses and a coherence sweep were outside this first comparison. All 33 tests passed, including quantization, no double application, upload-only placement, and checkpoint resume.

### Follow-up with the crystalline seed starter

Repeated the eight-bar comparison with `samples/seed1.png` and a crystal-specific prompt shared by both branches. The seed and other render and pulse settings were held fixed from the first experiment. Again, the first 12 generated frames matched pixel-for-pixel. At 7 seconds, after the pulse envelope had ended, the pre-FLUX branch retained a green core with an orange rim. At 12 seconds it developed colored nodes and a different radial structure while the post-render branch remained close to baseline. Mean absolute pixelwise chroma difference from baseline at 7 and 12 seconds was 6.89 and 9.43 levels for pre-FLUX, versus 0.61 and 0.65 for post-render. These values include structural differences and encoding variation. The two experiments used different starters and prompts, so the difference in effect size cannot be attributed to the starter alone. The comparison clip, contact sheet, exact storyboards, and plans are archived locally in `pre-flux-color-study-seed1`.

The project owner reviewed the crystalline-seed comparison and approved keeping pre-FLUX pulses as an opt-in feature. Post-render pulses remain the default for accents that should fade without redirecting recursive generation.

## 2026-12-13 — Manual Redux material-conditioning experiments

**User-validated milestone:** the latest iridescent-sphere reference produced a very good result, with glossy ceramic-like bubbles, localized colored highlights following curved surfaces, recognizable golden seed and broadly retained composition. Still-image evidence only; temporal stability is not yet established.

### Workflow and results
Initial stock Redux template used two image references (seed1.png and flat iridescent.jpg), optional prompt and an empty latent. It placed rainbow content behind the bubbles; reducing the second reference strength from 1 to 0.5 reduced the region occupied by iridescence rather than coating the bubbles.

Modified template: seed1.png -> VAE Encode -> SamplerCustomAdvanced latent_image; remove seed image's Redux conditioning branch. Only the material reference goes through SigLIP CLIP Vision Encode -> Apply Style Model -> Basic Guider, with FluxGuidance/text conditioning retained. FLUX.1-dev, Euler/simple, 20 steps, guidance 3.5, fixed seed 832735412007684, 1024x576, strength_type multiply. Visible prompt in original template: "Existing structures are preserved while the material is modified."

| Reference | Denoise | Redux strength | Observed outcome |
|---|---:|---:|---|
| Flat iridescent.jpg | 0.5 | 0.5 | Little visible material change |
| Flat iridescent.jpg | 0.7 | 1.0 | Glossier surfaces, localized rainbow, bubbles merge and seed boundaries soften |
| Flat iridescent.jpg | 0.6 | 1.0 | Better structural retention, limited localized iridescence |
| Flat iridescent.jpg | 0.6 | 1.5 | Similar result, only modest additional influence |
| iridescent_bubbles.jpg | 0.6 | 1.5 | Best result: rounded glossy surfaces and colored specular-like highlights, seed and overall composition retained |

The final comparison changes only the reference image among the visible settings. A reference showing material on curved 3D objects appears more useful than a flat rainbow swatch in this case. This is a hypothesis about material/lighting cues, not proof of independent material transfer: source and reference both contain spheres, and geometry still changes somewhat.


Further experiments and evidence tracking: [issue #22](https://github.com/bmantoni/thematic-evolution-ai-video-generator/issues/22#issuecomment-7670401294).

## Follow-up: geometric motif transfer
User tested fractal_colors_1.jpg (2D blue/orange recursive spiral) against seed1.png using the modified Redux img2img workflow, fixed seed 832735412007684, multiply mode, Euler/simple, 20 steps. At denoise 0.6 / strength 1.5, bubbles became intricate recursive spiral/ornamental structures while broadly retaining scene composition and lighting; at 0.5 / 1.0, influence was much subtler, notably concentric detail in the golden seed. User explicitly liked the result and sees potential for gradual introduction. Both parameters changed, so denoise dependence is not isolated. This broadens the opportunity beyond material transfer to visual motif conditioning. Next: fixed strength 1.5, sweep denoise 0.3–0.6, then short recursive sequence with ramped influence; evaluate accumulation and structural retention. No temporal behavior verified yet.

## December 14, 2026 · Reusable intake

For [issue #25](https://github.com/bmantoni/thematic-evolution-ai-video-generator/issues/25), Actions created revision 1 but received 403 opening the draft. Codex opened [draft #26](https://github.com/bmantoni/thematic-evolution-ai-video-generator/pull/26) through the connector. [Recovery](https://github.com/bmantoni/thematic-evolution-ai-video-generator/actions/runs/49260950121) attached it at revision 2 and posted one comment. [Repeat intake](https://github.com/bmantoni/thematic-evolution-ai-video-generator/actions/runs/49261087289) left the head and comment unchanged. No renderer, model or deployment ran.

## December 15, 2026 · Plan review

The automatic [planning run](https://github.com/bmantoni/thematic-evolution-ai-video-generator/actions/runs/49509161041) reused a draft after the owner moved PLAN_BUDGET to repository scope. The shared ledger retained one reservation after cleanup. In an offline compatibility check, the review parser matched all 15 milestones in [draft #40](https://github.com/bmantoni/thematic-evolution-ai-video-generator/pull/40). The fourth milestone asks for owner input, so only the first three can be approved together. No live decision or render was made.

## December 15, 2026 · Shared model allowance

Offline migration of the issue 42 planning record retained one reservation at its original expiry. Offline replay also recovered revision 19 of the Modal draft and selected the static inventory as its next approved check. The updated caller and review workflow use a common controller snapshot. No live model request or render was made.

## 2026-12-15 · Testing feedback before GPU use

Four different fixture colors made both feedback order and frame repetition measurable. The local renderer fed each generated result into the next request and encoded six copies per color at 1024×576 and 24 FPS. This establishes the offline timing and recursion path only. The draft remains paused pending hosted validation and separate paid approval.

### Separating the fixture from the task

Moved the policy, offline checks and build definition into this repository. The original fixture used seed 12345 at 120 BPM. Replaying with seed 90210 and 134 BPM passed all three checks, including the recursive input comparisons and decoded preview. The alternate values exercised the verifier without a model call. The hosted run remains unverified.

## 2026-12-15 · Ask the owner on the draft

The first three live milestones ended at revision 22. The next question needs
separate answers about model use, service access, environment secrets and
local planning. This repository defines those questions. The reusable framework
authenticates replies and records planning answers. Live validation is pending.

### Direct sourcing for issue 39

The owner confirmed license acceptance and reported configuring a Hugging Face secret in Modal. Pinning both upstream revisions lets us reproduce the verified local inventory without a laptop upload. The steering test asks about the secret name and environment without requesting its value. Matching local hashes does not establish remote access.

### Planning reply corrections

Issue #39, run 49680833740. The owner confirmed the Hugging Face setup, both GitHub secrets and local preparation. The Modal key has account-wide access. The writer lost the four answers when recording revise. The correction preserves that history and records yes, no, yes, yes. No remote execution was approved.

### Issue 39 runner preparation

Revision 25 restored the four answers without another paid interpretation. The owner accepted the account-wide Modal key for now. The runner check needs no such key. Keep the historical negative answer about a restricted user visible.

Using main 3148f56 and draft 0795e0a as data, the local fixture verified seed 12345, four recursive inputs and six repeats each. FFmpeg decoded 24 H.264 frames at 24 FPS, 1024x576 over one second. Both hashes matched tools/check_proof.py. All 40 tests passed with a shorter Windows temporary path. The new runner workflow and real inference remain untested remotely.

### Issue 39 Linux runtime preparation

[Runner check](https://github.com/bmantoni/thematic-evolution-ai-video-generator/actions/runs/49683204963) on 4491ce6 matched both local SHA-256 values and every simulated preview property. For the real proof, matched the development machine's ComfyUI revision and PyTorch pair. Verified the upstream archive hash, its requirements and all ten built-in graph nodes locally. The Linux amd64 resolver selected 106 packages. An offline hash-required resolution reproduced the package set. The staged renderer produced four dry-run entries without the local ComfyUI tree or weights.

No Docker or Podman runtime was available here. The Linux build, encoder smoke test, Modal driver compatibility and actual inference still need verification.

### Issue 39 build workflow preparation

After #52 merged, the Modal 1.7.0 API review identified Image.build as the build-only operation. The CLI image build publishes a name, which this proof does not need. The client and image dependencies have separate hash locks. Offline resolution selected 29 client packages. Tests exercise approval failures, changed files, a simulated successful image identity and a simulated failure with no application retry. No Modal build ran.

The Dockerfile API has no overall build timeout parameter. Bound the individual commands and the runner, then reconcile provider activity on interruption. The monthly spending limit cannot establish a per-run ceiling.

## 17. 2026-12-13 — Recursive Redux visual references (#23)

The engine augments the existing KSampler workflow with the export's SigLIP and Redux Apply Style Model branch only while a reference is active. The controlled test retained the standard sampler, weight dtype, and prompt conditioning. It did not use the export's alternative guider and sampling configuration. Explicit and seeded random activations are saved in the plan and run metadata, with image bytes archived for resume. Strength-only edits retain the current reference.

The three local branches used the same 512 × 288 crop of seed1, fixed seed 832735412007684, 3 generated FPS, 8 Euler/simple steps, denoise 0.42, zoom 1.008, feedback blend 0.75, and color coherence 0.45. The prompt was “Existing structures are preserved while the material is modified.” Redux strength was 1.5 in multiply mode on frames 1–5. All branches started with pixel-identical frame 0. Redux was off from frame 6 onward. After five active frames the iridescent branch had localized colored specular spots on rounded forms, while the fractal branch developed ring and eye-like motifs. Both still showed the warm seed and clustered forms but departed from the unconditioned branch in shape and placement. The new highlights and motifs were still visible in frame 8, two frames after deactivation. This short run does not establish longer-term geometry or temporal stability.

The nine-frame branches took 62.5 s off, 64.2 s iridescent, and 65.9 s fractal, including startup and preview encoding. Total GPU memory reported immediately after each branch was 10,885, 10,932 and 10,835 MiB respectively. Those were device-wide snapshots, not peak or model-isolated measurements. A separate five-frame live run switched off → iridescent → fractal → iridescent → off and recorded three activations with two archived image assets. The renderer reuses reference uploads by digest within a process. Actual ComfyUI encoding cache hit rates were not measured.

All 37 automated tests passed. Exact storyboards, frame plans, outputs, contact sheet and the 3-second comparison are archived locally in `redux-reference-study`. Artistic playback review is pending. #22 remains open for research.

### Matched benchmark after playback feedback

The user rejected the first recursive Redux comparison, including its unconditioned baseline, because contrast rose too quickly. That baseline used the standard graph, but the quick-test recipe used 512 × 288, 8 sampling steps, denoise 0.42, feedback blend 0.75, and zoom 1.008. It did not reproduce the one-shot manual benchmark.

At the screenshot settings (1024 × 576, 20 Euler/simple steps, denoise 0.60, fixed seed 832735412007684, fractal reference strength 1.5 in multiply mode), the exported graph reproduced the fine ornamentation and the engine graph also produced localized fractal detail. A second six-frame engine test used 1024 × 576, 20 steps, denoise 0.32, blend 0.40, and zoom 1.002. The first frame matched exactly across the two branches. The seed and composition remained recognizable at 1.67 seconds, with finer concentric detail in the Redux branch. The 90th-to-10th percentile grayscale span went from 127 levels to 134 with Redux off and 135 with Redux on. The revised settings were changed together, so this does not isolate the cause of the first run's contrast buildup. Images, comparisons and configs are archived locally under redux-matched-benchmark. The revised test awaits user review.

### Controlled branch from the approved production

Cloned the verified production checkpoint through frame 23 (5.75 seconds), preserving the original starter, active palette reference, and frame history. Both branches used the exact archived workflow and resolved sampler, seed, prompt, camera, blend, and coherence settings. The only generation difference was the fractal reference at strength 1.5 starting on frame 24. All eight newly generated Redux-off frames matched the original production pixel for pixel. Between 6.00 and 7.75 seconds, the active branch developed subtle curled and concentric details around the seed while retaining the broad composition and lighting. The 3-second side-by-side clip and both archived branch plans are in the local redux-production-ab workspace. This test did not evaluate recovery after disabling the reference.

### Denoise window during fractal Redux

Compared two 30-second renders with identical frame plans except for denoise and its recorded requested value on frames 29–57. The control stayed at 0.32 and the comparison used 0.45 only while the fractal reference was active at strength 1.5. Both reused the same 29 production frames and kept the same audio. At 10 seconds the 0.45 variant already had curved curls and a spiral core, while the 0.32 variant kept mostly rounded forms and a radial seed. The spiral geometry remained visible at 25 seconds after reference deactivation and return to 0.32, alongside the retained blue-and-amber palette. The 30-second comparison and its exact plans are saved locally in redux-fractal-30s-denoise045.

The project owner approved keeping Redux after reviewing the 0.45 comparison. Both columns of that comparison had the fractal reference at strength 1.5 from 7.25 through 14.25 seconds. The left column held the lower denoise setting and was not a Redux-off control. Eye-like ring details in that branch could persist after deactivation through the generated image feedback. The separate fully unconditioned checkpoint comparison matched all eight corresponding production frames exactly.

## 2026-12-15 - Recursive brightness and contrast

The original 60-frame Luminous Seed replay matched its archive pixel for pixel before integration. Repeated 8-bit conversion, affine resampling and blending contributed to darkening. Float feedback alone preserved brightness more effectively but left compressed contrast. In isolated 15-second tests at 14 seconds, recursive 15% luma matching gave luma standard deviations of 43.5, 60.1 and 47.8 for Luminous Seed, ceramic and lightning. Single-pass correction measured 19.0, 29.5 and 25.3. Fine textures still simplified.

Integrated the opt-in path and verified 12 camera and feedback comparisons against the isolated implementation, 1,204 unchanged archived frame settings and 40 passing tests, including interrupted resume. Started a separate 480-frame ceramic Miles From Mars validation at 130 BPM with pre-FLUX pulses, two temporary Redux references, easing, adaptive denoise, RIFE and audio modulation. The following entry records playback validation.

## 2026-12-16 - Miles From Mars, second reference production

The project owner approved the finished two-minute render after playback. The ceramic palette carried through the fractal, bubble and desert transitions. The gradual darkening seen in earlier runs was absent. The owner reported sharper forms emerging over time and a close musical response from the combination of pulses and denoise changes. These are observations from this production. The 15-second comparisons above isolate luminance matching more closely.

The run used 130 BPM, four beats per bar, 480 FLUX frames, luminance coherence 0.15 and the ceramic starter. The pre-FLUX pulses at bars 3 and 7 alternated with Redux activations at bars 5 and 9. Turning the references off at bars 7 and 11 allowed the motifs to evolve through feedback. At bar 17 a denoise change and bloom accompanied the move into a desert scene. FFprobe confirmed 2,880 H.264 frames at 1024 by 576 and 24 FPS with 120 seconds of AAC audio.

Keep the Luminous Seed production as the original baseline. Use samples/storyboard_miles_from_mars.json as the second reference and adjust pulse intervals and transition bars to the next track. The sample includes the ceramic starter and both Redux images. Its output folder is distinct from the local validation run and RIFE resolves from PATH. The local audio and rendered media stay outside the repository.

### Issue 39 CPU image and transfer preparation

The build on feedc8f returned im-EouecHAZtLWCcWvbNoapQX. Its context hash matched local staging. The app finished with zero live containers or sandboxes. Modal displayed $0.00 for the image build at inspection time.

The transfer uses one sandbox and a dedicated v2 Volume. Background commits can persist partial writes, so a directory listing alone cannot prove readiness. Tests with synthetic bytes exercise readback corruption, incomplete storage, safe reuse, credential stripping on redirects, interruption and receipt mismatch. The live transfer remains untested.

### Issue 39 first provisioning attempt

[Run 49755702350](https://github.com/bmantoni/thematic-evolution-ai-video-generator/actions/runs/49755702350) ended with RuntimeError on the runner and ValueError in Modal. The app stopped with zero live sandboxes and containers. The new Volume showed no files. No receipt was verified. The original logging suppressed the failing check along with the sensitive exception text. Fixed exit categories distinguish failures without exposing credentials or signed URLs. Token whitespace and empty expected directories are covered by regression tests. The original cause remains unconfirmed.

### Issue 39 mount check

[Attempt two](https://github.com/bmantoni/thematic-evolution-ai-video-generator/actions/runs/49756989333) returned Invalid Volume mount before the first HTTP request. The old guard combined a symbolic link and a missing or non-directory path into the same error. The dashboard showed an empty v2 Volume and a stopped app with no live workers. The exact mount layout remains unknown. The replacement checks a fresh random file on the named Volume before allowing downloads. Verification on Modal requires another authorized attempt.

## 2026-12-16 - Moving 34 GB of FLUX weights with a short Python job

[Issue 39](https://github.com/bmantoni/thematic-evolution-ai-video-generator/issues/39) reached a useful milestone. After the owner enabled gated access on Hugging Face, [the fourth attempt](https://github.com/bmantoni/thematic-evolution-ai-video-generator/actions/runs/49758938366) verified all four files in a private Modal Volume. We moved 34,172,222,116 bytes without sending the weights through the laptop or GitHub Actions. GitHub read back a 1.1 KiB receipt.

### Where the Python ran

The [Actions workflow](../.github/workflows/provision-models.yml) ran [provision_models.py](../tools/provision_models.py) on a GitHub-hosted Ubuntu runner. The runner checked the owner approval and exact main commit. The Modal SDK picked up the Modal credentials from the step environment and handled the gRPC calls. We could describe the job in Python, wait for it to finish and check its exit status.

The interesting line was `Sandbox.create()`. We passed the [download worker's source](../deploy/proof/download_models.py) to Python inside the [image we had already built](https://github.com/bmantoni/thematic-evolution-ai-video-generator/actions/runs/49689641364), along with the pinned inventory and a mount check. That let us change the downloader between attempts without rebuilding the image or deploying a service. Only the CPU sandbox received the Hugging Face token. It streamed the files directly into the Volume. The sandbox stopped and the weights stayed available for a future GPU job.

### What we still had to get right

Our first mount check rejected the sandbox path without telling us whether the intended storage was reachable. We replaced it with a concrete test. The runner wrote 32 random bytes through the Volume API and sent their SHA-256 digest to the sandbox. Before requesting a single model byte, the sandbox had to read the same bytes through its filesystem mount. The runner removed the probe afterward.

That check passed on [attempt three](https://github.com/bmantoni/thematic-evolution-ai-video-generator/actions/runs/49758033494), which exposed a separate Hugging Face permission problem. Fixed error categories let us distinguish the two failures without logging tokens or signed URLs. On success the worker checked sizes and hashes during download, synced the Volume, reread every file and wrote `verified.json` last. The runner compared the persisted receipt with the [approved inventory](https://github.com/bmantoni/thematic-evolution-ai-video-generator/blob/71516d90fda93b1bd6209003096361351f14cbf1/.engineering/model-sources.json). A partial download could survive a failed sandbox, so the presence of files alone was never enough.

### What Modal saved us compared with AWS

Starting from scratch on AWS, we would likely have used Terraform to define an ECS cluster and a [standalone Fargate task](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/standalone-tasks.html). Fargate would manage the hosts. We would still have wired up the task definition, image access, IAM roles, secret injection, logs, [subnets, security groups and outbound internet access](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/fargate-task-networking.html). To give a later GPU job the same filesystem view, we could have added [EFS](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/efs-volumes.html) and configured its mounts and access rules.

Lambda was another option. The largest file alone was 23.8 GB, more than twice the [10,240 MB temporary storage limit](https://docs.aws.amazon.com/lambda/latest/dg/gettingstarted-limits.html). We would have needed to stream it to persistent storage such as S3 or mount a filesystem, then design how the renderer would read it. Existing AWS infrastructure could narrow that gap. We could also have used the AWS SDK directly.

With Modal, once the image, Secret and Volume existed, we attached all three and set the resource limits in one SDK call. We spent our engineering time on permissions, integrity and recovery. Modal showed one sandbox created, zero live workers afterward and $0.02 in app usage at inspection time. Persistent storage is separate. We did not benchmark AWS costs or engineering hours.

### Issue 39 private render preparation

[Journal PR #57](https://github.com/bmantoni/thematic-evolution-ai-video-generator/pull/57) recorded the verified transfer. The next question is whether the exact image can see those files in the right ComfyUI menus and persist a result without writing to the model Volume. A CPU rehearsal can answer that before we allocate an L40S. The rehearsal runs the private server without submitting a prompt.

The image was built before the Miles From Mars renderer updates. Pin the seven original inputs and record both the image identity and orchestration revision. The offline checks verified the source hashes, CLI flags, SDK signatures and failure paths. The rehearsal, GPU readiness and actual rendering still require live verification.

### Issue 39 - From CPU discovery to a pinned GPU proof

[Run 49765317637](https://github.com/bmantoni/thematic-evolution-ai-video-generator/actions/runs/49765317637) verified ComfyUI discovery and read back a private receipt on the separate output Volume. Modal showed zero live containers and sandboxes afterward.

While the proof was underway, 6ecc2ef added Redux references and luminance feedback. The image still contains feedc8f. This gives us a concrete deployment test. Keep the proof on the rehearsed image, record the orchestration and engine revisions separately and test future promotion and rollback in #59 and #60. The build file list needs to cover the new modules before that promotion.

The milestone 11 offline check ran the original renderer against simulated ComfyUI responses. Four recursive inputs produced a 24-frame preview. FFmpeg on this machine rejected the older vsync option, so the shared decoder uses fps_mode passthrough to count frames without duplication. Only a live run can establish CUDA and FLUX behavior.

### Issue 39 - Measuring the recursive renderer

The first L40S proof succeeded in [one attempt](https://github.com/bmantoni/thematic-evolution-ai-video-generator/actions/runs/49771725567). The 80.4-second render and retrieval step combined provisioning, startup, generation, encoding and retrieval. Dividing that number by four obscures steady-state throughput.

For milestone 11.1, time the same renderer on each machine at the point where a generated frame is safely checkpointed. Keep the first sample separate because it includes model loading. Change only the duration of the original storyboard. Verify an identical digest and the same model inventory before comparing results. The portable installation and image use the same ComfyUI commit and PyTorch 2.14.1.

### 2026-12-16 - Milestone 11.1 benchmark results

[PR #62](https://github.com/bmantoni/thematic-evolution-ai-video-generator/pull/62) added checkpoint timing. We ran one fresh ComfyUI process per system using engine `feedc8f`, the same verified weights, seed 12345 and 20 Euler steps per generated frame. Both runs decoded 120 H.264 frames at 1024 x 576 and 24 FPS. The [L40S run](https://github.com/bmantoni/thematic-evolution-ai-video-generator/actions/runs/49775510174) used the identical five-second storyboard (SHA-256 `6b6abb8af3a65f290ce4793d19e8c755145ef056eaabb1add565836cec1490b8`).

| Measurement | Laptop RTX 5070 Ti | Modal L40S |
| --- | ---: | ---: |
| ComfyUI startup | 18.3 s | 14.4 s |
| First generated frame | 44.7 s | 55.5 s |
| Median of frames 2 through 20 | 26.4 s | 6.6 s |
| Mean of frames 2 through 20 | 25.9 s | 7.1 s |
| Mean of all 20 frames | 26.8 s | 9.5 s |
| Video encoding | 0.6 s | 1.0 s |
| Renderer runtime | 8 min 58 s | 3 min 13 s |
| Overall runtime | 9 min 16 s | 12 min 19 s |
| Reported Modal compute cost | N/A | $0.12 |

The L40S was about four times faster on the median subsequent frame and 2.79 times faster across the renderer. Checkpoint intervals include polling, feedback and disk writes. The laptop still delivered this short clip sooner. Local timing ran from server launch after weight verification through renderer exit. Cloud timing covered the GitHub job, including setup and independent decoding. The Modal client alone took 11 min 27 s. About 7 min 41 s elapsed between requesting the sandbox and entering worker code, estimated across two clocks. We could not establish the cause. Storage took 2.79 s and retrieval 3.50 s.

#### Longer projects

Multiplying the measured warm mean of 7.13 s by each historical frame count gives the following projections. Local totals include preview encoding. The Modal estimates exclude startup and post-processing. Creative settings differ and neither project was rerun on Modal.

| Project | Generated frames | Historical local runtime | Projected Modal generation |
| --- | ---: | ---: | ---: |
| Miles From Mars | 480 | 3 h 13 min | 57 min |
| Luminous Seed | 1,204 | 7 h 35 min | 2 h 23 min |

The app reported $0.12 for 20 generated frames, or about $0.006 per generated frame. Twelve equivalent five-second runs would cost about $1.44 per finished minute at four generated frames per second. A continuous render can spread startup over more frames. These estimates exclude persistent storage and runner charges. Both servers stopped and Modal showed zero live sandboxes. One sample per system leaves future availability and throughput uncertain.

### Issue 59 - Keep deployment independent from a running render

A change to main can arrive between frames or while a checkpoint is paused. We gave each release an identity derived from its manifest and recorded each render's selection before requesting GPU time. The registry uses one ordinary Git push for the release and default. The job with repository write access has no Modal credentials.

The reconstructed baseline context matched the original build digest. A temporary Git remote rejected a competing promotion after a render recorded its binding. An offline fixture interrupted generation after two checkpoints, promoted a different default and restored the original binding to finish the remaining two frames. This tests the handoff locally. Live deployment and rollback remain to be verified.

### Issue 60 - Separate the Redux weights from the base release

The first registry entry reused the rehearsed image. When preparing the next engine, we found that both local optional model files matched the public Hugging Face file metadata byte for byte by size and SHA-256. Together they add 985,568,872 bytes. A separate digest-named Volume lets us retain the existing 34,172,222,116 verified bytes and avoids changing the base receipt. The gated Redux file comes first so a denied request stops before the larger vision encoder download.

We condensed the Miles From Mars reference changes into four frames and held seed and luminance coherence constant. An offline test used simulated ComfyUI responses to check the two reference activations, their strengths, deactivation and the 24-frame video. Model access, real conditioning and visual fidelity still require live verification.

### Issue 60 - Test a candidate without changing the default

[The Redux transfer](https://github.com/bmantoni/thematic-evolution-ai-video-generator/actions/runs/49928496838) verified 985,568,872 bytes on a dedicated Volume. The previous deployment workflow promoted every successful build. A candidate can now enter the registry independently, leaving existing and new default renders on V1 until an explicit promotion.

A local CPU-only run of the pinned ComfyUI revision discovered all 15 graph nodes and six filenames using temporary placeholder files in two directories. This tested the loader menus and extra search path without loading weights. The remote worker checks receipts, read-only access and sizes against the provisioned Volumes. Only a subsequent GPU render can verify conditioning and visual quality.

## Milestone 13.3 — Testing a release switch mid-render

The existing resume path required an interruption. A controlled stop after the second durable write lets us exercise that path without racing a cancellation. The runner reads the sealed files back from private storage and compares both frame hashes after resume. A separate default render exercises the new image on the same board.

Offline, the registered engines ran against a simulated ComfyUI endpoint with their pinned source files and storyboard. V1 resumed from two frames and V2 started fresh. Both previews decoded successfully. Registry tests also verified that rolling back preserves V2 bindings. Live GPU continuity and creative Redux validation need separate evidence.

[Live continuation](https://github.com/bmantoni/thematic-evolution-ai-video-generator/actions/runs/50011355825) retained the V1 image after V2 promotion and preserved both checkpoint hashes. The [fresh default V2 render](https://github.com/bmantoni/thematic-evolution-ai-video-generator/actions/runs/50011987462) matched all four V1 frames and the complete MP4 byte for byte. V2 stayed live by owner choice. Rollback was tested offline.

## Milestone 13.4 — Measuring luminance correction

Comparing successive recursive frames mixes camera motion, conditioning and feedback. We can isolate the luminance pass by processing the same generated pixels twice on CPU and feeding only the intended result forward. An offline simulation with the registered V2 source, ceramic starter and two JPEGs verified the four submitted graphs and decoded 24 video frames. The correction reduced grayscale distribution distance on all four simulated frames. Live model behavior and artistic quality still need separate evaluation.

[The live Redux test](https://github.com/bmantoni/thematic-evolution-ai-video-generator/actions/runs/50014256631) verified both references and reduced mean grayscale distribution distance by 5.12% relative to the same generated images with correction disabled. The first frame stayed unchanged. The owner accepted the preview and closed #60.

## Milestone 14 — Workflow consolidation

The baseline storyboard was still being fetched from draft #40 even when deploying a new engine. We copied the reviewed bytes to samples/storyboard_modal_proof.json and kept the SHA-256 check. An ordinary checkout can now stage both boards. [The original trial record](../deploy/proof/issue-39-review.md) separates the earlier acceptance work from the Redux result.

The five remaining workflows include two upstream AE callers and three Modal operations. One model provisioning dispatch runs the existing two bounded CPU transfers in sequence. Separate receipts preserve V1 compatibility and let an operator identify which inventory finished after an interruption.

The AE callers matched the examples at fb7552e. They are copied and pinned, so maintainers must explicitly review and adopt updates. Intake and plan review are reusable. The retired three-stage worker and owner question handler were tied to #39 and PR #40. Issue #69 will expose any missing handoffs for a new task.

## 2026-12-18 | Issue #69 owner review

Engineering intake run 18 turned the owner label into a 15-milestone draft on PR #72. Review run 43 reserved a steering slot but stopped before inference because the credential was unavailable. The controller saved an unanswered clarification. The paired AE upgrade passed drift checks. We replaced an early numbered-list shortcut with a budgeted retry through the normal model. This allows partial answers and prose without imposing a format. Live recovery remains pending. No render or implementation was started.

## 2026-12-18 | Detailed design feedback on PR #72

Run 44 recovered answers 1 through 3 via the interpreter. Run 45 rejected a 2,264-character reply before spending a slot. The adoption upgrade to AE 65ae590 allows the owner to retry that original reply under the new limit. The implementation and GPU comparison still require separate decisions.

## 2026-12-18 | Planning from recorded answers

Run 46 preserved the complete owner reply and linked it to questions 4 through 6. The old review process immediately asked for cost limits and future receipts. AE 8336ccd can reconsider the project checkout together with both replies, propose estimates and identify human handoffs. The installer upgraded both standard callers. The task draft remains separate from this integration change.

### 2026-12-18 · Recovering the second worker

Run 48 published resolution handling, then stopped when the input-validation worker flagged an implementation choice. All three configured checks passed but the suite missed the new resolution tests. Adoption now includes an additional project check for editable test modules. Recovery must keep milestone 1 and recheck the approved draft before spending another slot.

### 2026-12-18 · Exercise the actual codec in the sandbox

Run 49 published input validation and checkpoint recovery, then stopped at the editable suite. The proposed decode test would skip without FFmpeg. The old receipt could not identify other errors. We now provide both tools and require the tests to run. Diagnostics report categories and test identifiers while excluding assertion text and subtest inputs.

### 2026-12-18 · Review the public preview separately

Run 50 completed milestones 4 and 5 on draft #72 with offline codec coverage at both sizes. The next decision concerns the public one-second preview. It uses simulated inference, accepts no private files, retains a JSON report and has a zero provider budget. Adoption now lets AE ask that specific question without repeating the workers.

### 2026-12-19 · Integration gaps found before merge

Independent inspection found the missing resolution helper in the engine package and an operation runner pinned before checkpoint recovery support. The old controller failed at event 20. The updated controller replayed all 32 events on draft #72. The new adoption also enables an owner-dispatched source review and a separate pinned public preview before merge. Neither hosted workflow has been dispatched for this change.
