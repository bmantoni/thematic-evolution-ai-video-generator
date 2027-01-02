# Milestone 20 | Deploying the scene engine

[Development journal](../development-journal.md) · [Current project context](../project-context.md)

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
