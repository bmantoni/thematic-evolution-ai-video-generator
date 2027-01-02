# Thematic Evolution AI Video Generator v2.0.0

**[Watch Porcelain Passage on YouTube](https://youtu.be/X_WO8QgdEOU)** · 2 minutes · [Editable storyboard](https://github.com/bmantoni/thematic-evolution-ai-video-generator/blob/v2.0.0/samples/porcelain-passage.json) · [Wolf starter](https://github.com/bmantoni/thematic-evolution-ai-video-generator/blob/v2.0.0/samples/starters/wolf1.png)

## Direct the journey, then animate it

A wolf blinks, its fur curls into glazed spirals, and a cavern opens inside the pattern. In v2 you can describe that journey as a series of scenes. Give each scene an arrival time, describe how the previous scene transforms, and tell the engine what should keep moving once you arrive.

- **Choose the keyframes.** Z-Image Base explores transformations in local ComfyUI. CPU CLIP helps rank the results. Accept the suggested route or choose intermediate images in the browser before spending on animation.
- **Animate four seconds at a time.** LTX turns the chosen images into motion at 24 fps. The next shot starts from the previous endpoint. Run LTX on Modal or on a capable local GPU.
- **Revise one part of the film.** Preview the cost, limit new shots, reconnect after a disconnect and reuse verified takes. Automatic finishing eases the camera and smooths abrupt changes across shots.

## Try the included film

Extract `thematic-evolution-ai-video-generator-v2.0.0.zip`, [install the CLI](https://github.com/bmantoni/thematic-evolution-ai-video-generator/blob/v2.0.0/docs/linux.md#install-once) and run these commands from the extracted folder in Bash. Neither command starts a render.

```bash
./visualizer plan samples/porcelain-passage.json
./visualizer produce samples/porcelain-passage.json --through 4
```

The plan contains 30 shots at 1792 × 1008. The second command estimates the opening shot. Follow the [walkthrough](https://github.com/bmantoni/thematic-evolution-ai-video-generator/blob/v2.0.0/README.md#try-the-porcelain-passage-reference-storyboard) to work on a copy. The public storyboard describes the porcelain texture in words. The film used a private reference, hand-picked guides and a fixed final portrait. Your version will vary.

## Updating from v1.4.0

Keep existing projects with the [v1 renderer](https://github.com/bmantoni/thematic-evolution-ai-video-generator/blob/v2.0.0/LEGACY.md). Start new films with the hybrid storyboard. [Migration and setup](https://github.com/bmantoni/thematic-evolution-ai-video-generator/blob/v2.0.0/docs/migration-v2.md) covers the new models, the local and Modal split, and how to resume an older project. Download [model files separately](https://github.com/bmantoni/thematic-evolution-ai-video-generator/blob/v2.0.0/docs/hybrid-models.md) and review the terms for your use.

## Verification

The [candidate trial](https://github.com/bmantoni/thematic-evolution-ai-video-generator/blob/v2.0.0/docs/hybrid-readiness.md#265-candidate-validation) covered fresh Linux and WSL clients, a CPU rehearsal, one four-second L40S preview and retrieval of all 97 source frames. The [version mapping](https://github.com/bmantoni/thematic-evolution-ai-video-generator/blob/v2.0.0/tools/hybrid/versions.json) pins the animation release built from [3a7b5e9](https://github.com/bmantoni/thematic-evolution-ai-video-generator/commit/3a7b5e96a3e5e3c6cb89ab4c2a005f26cbb07b0d).

[Full changes since v1.4.0](https://github.com/bmantoni/thematic-evolution-ai-video-generator/compare/v1.4.0...v2.0.0)
