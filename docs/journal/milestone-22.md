# Milestone 22 | Why sharper fractals lost detail

[Development journal](../development-journal.md) · [Current project context](../project-context.md)

[Scale](#milestone-221--measure-scenes-at-a-common-scale-136) · [Research](#milestone-22-research--can-a-zoom-reveal-new-worlds-inside-a-bead-136) · [Matched runs](#milestone-224--where-the-fractal-loses-texture-136)

## Integration check after 21.3 (#136)

Offline replay of the saved High take still selected frame 45 with normalized measurements and missed the cavern with both detectors. Both detectors agreed on all three local branches. They selected 29 and 48 on the cavern take, 29 alone on the first forest take, and 29 and 49 on the revised forest. The nested branch test checks that editing the next scene and resuming after the parent moves preserve the original measurement boundary.

## Milestone 22.4 · Where the fractal loses texture (#136)

We moved diagnostics ahead of timing and fallback changes. Starting with the same High frame 45, we generated frames 46–61 locally three times through ComfyUI at 1792 × 1008. The 48 submissions used matching prompts, seeds, sampler settings and Redux schedules across runs. The camera and pre-cut history were identical. Each run kept the original missed anchor so a change in stabilization could not explain a change in texture. The starting frame, first camera input and first prediction matched byte for byte.

In the direct run, each FLUX prediction went through the next camera step with no blend or correction. The second treatment used the existing frequency-aware blend alone. The full treatment added color and luminance coherence against the same wolf starter. The table shows **the last frame**. Edge coverage and color endpoints follow the [feedback measurements](../frame-analysis.md#diagnose-contrast-and-color-drift).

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

**Decision.** Bound the long edge of the grayscale measurement copy at 1024 pixels for automatic scenes. Keep manual holds and native frame diagnostics intact. Pin the behavior across continuation and retain the prior detector on searches already underway at a branch cut. See [offline replay](../frame-analysis.md#compare-scene-detection-at-two-scales).

This was an offline test. The images after frame 45 still reflect the original feedback loop. A future generative comparison must start before the fractal search to assess the resulting motion, contrast and next transformation. No new GPU run or release was made.
