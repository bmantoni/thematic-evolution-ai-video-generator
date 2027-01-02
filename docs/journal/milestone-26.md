# Milestone 26 | Shipping v2.0.0

[Development journal](../development-journal.md) · [Current project context](../project-context.md)

[Release](#v200-released) · [Trial](#milestone-265--checking-a-candidate-from-an-empty-client-157) · [Setup](#milestone-261--decide-on-stills-before-paying-for-motion-157)

## v2.0.0 released

[Milestone 26](https://github.com/bmantoni/thematic-evolution-ai-video-generator/issues/157) closed with [PR #169](https://github.com/bmantoni/thematic-evolution-ai-video-generator/pull/169). [GitHub published v2.0.0](https://github.com/bmantoni/thematic-evolution-ai-video-generator/releases/tag/v2.0.0) at `fefdd87a4430b34af5e0e8333dd5961f1d0657ce`. The [Modal promotion](https://github.com/bmantoni/thematic-evolution-ai-video-generator/actions/runs/53297714647) skipped the build and rehearsed the existing candidate on CPU. We read the default back from Modal and verified that it and the CLI version pin resolved to the same worker, templates and weights. The separate legacy default stayed on v1.4.0.

The application and GPU image have different source commits. We could improve the packaging, documentation and animated walkthrough after the GPU trial because the archived build inputs still matched the image built from `3a7b5e9`. Keep checking that boundary when publishing a client against a previously tested worker.

| Verification | Result |
| --- | --- |
| [Linux CI](https://github.com/bmantoni/thematic-evolution-ai-video-generator/actions/runs/53296970685) and clean ZIP extraction | CI passed. All 605 tests passed from the final ZIP. Its 261 files matched the reviewed payload, including the artist-approved WebP. |
| Public storyboard in a separate directory | Planned 30 shots over 120 seconds and estimated one shot and the full film offline. |
| Live animation | [26.5](../hybrid-readiness.md#265-candidate-validation) exercised one four-second wolf preview. Promotion reused that candidate without a new GPU render. |
| Published ZIP SHA-256 | `c0820a7bfb46a3fb9248a7a04ea650893e1ae48af5d8150451f7bf0ac2f74880` |

## Milestone 26.6 | Packaging the tested engine (#157)

The [two-minute film](https://youtu.be/X_WO8QgdEOU) and the four-second deployment check serve different purposes. The first shows the creative result. The second identifies the exact animation candidate we verified. We checked the public video page signed out and paired it with the editable board and starter.

The v2 release mapping resolved to the rehearsed candidate from a clean WSL client. Reconstructing the build context from the ZIP lets us update the client and guides after rehearsal while catching changes to model inputs, image dependencies, animation code or the preview itself. Keep the tag target and ZIP checksum together when publishing. Changing the Git commit changes the archive identity even if the files are the same.

## Milestone 26.5 | Checking a candidate from an empty client (#157)

The [validation record](../hybrid-readiness.md#265-candidate-validation) separates the parts that ran on real models from the ones we simulated. An isolated Ubuntu client needed no legacy renderer to plan or exercise the production flow. The new WSL matcher reproduced the saved scores and keyframe choices on both searches. Repeating the timing analysis gave the same source pairs. Compare frame selection and interpolation within numerical tolerance when verifying an edit across installations.

We reused the existing LTX volume. The candidate image took 108 seconds to build and 61 seconds to rehearse, including full weight hashes. In the live preview the wolf blinked and turned toward the viewer. The four seconds took 107.3 worker seconds. The 97th image belongs to the next shot. Checking both the four-second movie and the entire source archive from a second connection confirmed that distinction without starting another job.

The GPU preview established that the staged image can animate a starter. It did not reproduce the directed wolf-to-fractal opening, which needs the discovery and review steps. Keep the public demonstration separate from the deployment check.

## Milestone 26.4 | Releasing the animation worker (#157)

The [deployment workflows](../hybrid-deployment.md) follow the split we used to make both films. Discovery and frame selection happen locally. Only LTX needs a persistent GPU-ready environment on Modal. The old research volume already contains the three files in the right order. Check its receipt and sizes before downloading anything, then verify the content hashes during CPU rehearsal. Keep the compiler and Python header probe in the image build because the first LTX experiment failed when Triton needed to compile a kernel.

The hybrid release ID binds the worker, workflows, image and model inventory. A candidate gets an ID before anyone changes the default. The CLI accepts a specific ID so an artist can keep using it across editing sessions. A GitHub preview records its resolved selection before launching one sandbox. The image carries the public wolf starter, prompt and preview implementation so an older release can still run its own check.

We tested the lifecycle with simulated provider responses. A local rehearsal packaged the public starter and used a repeated still in place of inference. Real FFmpeg produced and decoded exactly 96 frames at 1792 × 1008 and 24 fps, and the receipt hash matched. Live image construction, the six-minute CPU check of the mounted weights and the L40S preview still need separate validation. The v1 registry and its default are independent.

## Milestone 26.3 | What a model checksum can tell us (#157)

The [hybrid inventory](../../tools/hybrid/models.json) now describes the files used for each stage. Keep the wire format for LTX stable. Reordering the same three models would give the worker a new volume name and make saved shots look stale. License notes and changes to discovery should never invalidate an approved animation on their own.

We checked the six large local weights, three CPU matcher files, eleven optional reference files and two RIFE files with `./visualizer models`. The [source review](../hybrid-models.md#sources-and-terms) found a byte-identical autoencoder in both the Z-Image export and Black Forest Labs’ Schnell distribution. That gives us a reproducible source without changing the artwork. We cannot reconstruct where the historical copy came from. Preserve download origins during provisioning. Resolve the Gemma export and interpolation weight terms before offering a hosted product.

The working setup split CPU ranking and Modal across two Python environments. A combined requirements file makes the normal client easier to install while keeping ComfyUI separate. Offline dependency resolution used the existing environments. A clean install and a live deployment still belong to 26.5.

## Milestone 26.2 | Separating the engine without losing work (#157)

The main migration risk was making a saved film look like a new production. The client identifies a take by the model inventory, generated workflow, source and guide pixels. We preserved those inputs and the saved director versions while grouping [the engine components](../hybrid-readiness.md#ownership-and-dependencies). We kept the original v1 entry point because deployment inventories and local bundle commands use its exact path.

For the two public hybrid boards, the plan, review JSON, preview and calculated shot identities matched the pre-move baseline at `9143162`. The identity comparison covered production versions 1, 2 and 3. The v1 engine, runner and scene package bytes and the release input files also matched.

A second rehearsal used the pre-move CLI with simulated image and video providers to save four shots and two reviewed transitions. In a temporary source tree without the v1 renderer or research commands, the new CLI retained the choices, estimated zero new jobs and rebuilt the same 16-second MP4 byte for byte. FFmpeg ran locally. This checked compatibility in the existing Python environment. A fresh machine and live candidate still need validation under 26.5.

## Milestone 26.1 | Decide on stills before paying for motion (#157)

The 76-second transfer film used five local LTX shots and fourteen Modal shots. Local animation worked, but a later attempt coincided with driver errors and a Windows restart. The artist can make most of the important decisions on stills. In the last journey, changing the destination from candidate 4 to 6 was a meaningful creative choice before animation. Local Z-Image discovery and CPU ranking let the artist make that decision without spending on a cloud shot.

For v2, recommend local discovery and optional review, Modal LTX animation and local finishing. Later searches depend on the actual endpoint of an earlier shot. Budget and review in stages. A plain production preview estimates Modal compute offline. Execution still requires an explicit provider, execution flag and positive per-command shot limit.

The [public Porcelain Passage board](../../samples/porcelain-passage.json) uses the existing wolf portrait and describes the porcelain relief in words. We checked the original 30 shot boundaries, behaviors and scene assignments against the private board. Explicit transition lengths retain its timing under the newer defaults. The original reference, artist decisions and fixed return frame stay private. The [release checklist](../release-example.md) pairs future demos with their editable inputs.

A clean source ZIP previewed the full 30 shots and the opening alone without a provider request. In a separate offline rehearsal, simulated stills and animation exercised the first three shots. The coordinator reused the four-second opening and paused for review at 8 and 12 seconds. These checks cover the workflow. The public adaptation has yet to be rendered with live models.
