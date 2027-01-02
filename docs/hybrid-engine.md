# Milestone 24 · From storyboard to film

[Track the seven increments in #139](https://github.com/bmantoni/thematic-evolution-ai-video-generator/issues/139) · [Replay the reference](reference-production.md) · [Experimental shot planner](hybrid-sequence.md) · [Decision history](journal/milestone-24.md)

**Current result.** The artist approved the return to the wolf in the 120-second *Porcelain Passage* loop. The film used a saved opening, directed experiments and chapter-by-chapter production. It has 2,880 frames at 24 fps. A private rebuild from the selected shots matched the approved loop byte for byte. You can [check your own exports offline](reference-production.md#compare-a-complete-film). The [coordinator](hybrid-cli.md#produce-a-complete-storyboard) completed an offline rehearsal with the full storyboard and simulated model output. A second, unrelated 76-second film combined local discovery, artist overrides, local and Modal shots, and automatic finishing. The artist approved the result after several revisions. See the [transfer trial](journal/milestone-24.md#milestone-2474--an-unrelated-film-from-discovery-to-final-review-146).

Start with [creative principles](authoring/creative-principles.md) to plan a scene. The [hybrid CLI](hybrid-cli.md) supports discovery, review, [shot direction](hybrid-cli.md#direct-a-transition), [production and recovery](hybrid-cli.md#render-and-resume-a-chapter) and [motion finishing](hybrid-cli.md#finish-camera-motion-locally). The engine coordinates scene handoffs and can [finish the full timeline](hybrid-cli.md#finish-a-whole-film-automatically). The artist can protect intentional pauses, opt into a loop and judge the finished movement. See [#146](https://github.com/bmantoni/thematic-evolution-ai-video-generator/issues/146) for the completed integration assessment and [#157](https://github.com/bmantoni/thematic-evolution-ai-video-generator/issues/157) for release preparation.

## Proposed Modal discovery

**Status.** Today the CLI generates stills on local ComfyUI, ranks them with local CPU CLIP and can send the animation to Modal. A future option could allow discovery on a computer without a local GPU. The v2.0 workflow keeps discovery and review local. No new cloud command is available yet.

1. **Provision once.** Pin Z-Image Base, Qwen, the image VAE and ComfyUI. Verify the VAE source, licensing, revisions, sizes and hashes before downloading directly into a versioned Modal volume. Keep the LTX volume separate. Test reference conditioning with pinned RFInversion and UntwistingRoPE nodes before enabling it. Flag unsupported boards before spending.
2. **Collect one transition per worker.** Share the existing discovery recipe with a Modal adapter. Send the verified incoming frame, optional camera projection and reference, prompts, seeds and sampling settings. Run the three to six recursive steps in one bounded sandbox, keeping the models warm. Persist each PNG with its parent hash and workflow. Check the returned chain against the requested inputs. Reconnect to a submitted job before considering new work.
3. **Return control to the artist.** Release the GPU before review. Reuse the local CLIP matcher, browser, saved overrides and production record. A CPU-only laptop can rank images. A later hosted service can run that same step on its own CPU. Selecting or changing a guide should never submit animation. Preview discovery costs separately from animation and require explicit execution for either. Preserve the local workflow and avoid silent fallback between providers.
4. **Prove the entire path.** First exercise cancellation, reuse, corrupted receipts and reconnect with offline doubles. Then, with separate approval, use the same cathedral handoff for one timed cloud discovery. Compare route quality, time, storage and actual cost with the local trial. Expect equivalent inputs and controls across hardware, with some variation in pixels. After artist review, test the existing LTX handoff on a machine without local ComfyUI. Verify no extra calls on reopening and no paid retry after a disconnect.

## The two-minute test

| Seconds | Direction | What to watch |
| --- | --- | --- |
| 0–8 | Wolf → porcelain fractal | A blink, a change of material, then a bloom |
| 8–16 | Journey into the fractal → crystalline cavern | The landscape is visible inside the geode before the rim clears |
| 16–32 | Crystal river → twin-sun valley | Water moves independently of the camera as the view opens |
| 32–56 | Valley → living crystalline forest | The terrain evolves without disorienting the viewer |
| 56–64 | Forest → luminous organic civilization | Structures grow from existing forms |
| 64–80 | Journey inside a luminous organism | Follow the river under the bridge. Its ribs should surround the viewer as living tissue. |
| 80–96 | Microscopic → cosmic structures | A change of scale leads to sustained motion |
| 96–112 | Pull back into a planetary landscape | The expanding field of view retains a recognizable subject |
| 112–120 | Planetary landscape → wolf’s eye | The final view and motion lead back into the opening |

These are chapter spans. Within a chapter, a cue marks an arrival. For example, the approved opening reaches the fractal at 4 seconds and elaborates until 8. Keep it as the reference while extending the film. The last chapter tests deliberate control of a destination. Play the end into the start to judge continuity. A matching still alone cannot establish a seamless loop.

## Authoring contract

This simplified sketch omits the 12-second geode cue used by the archived film. Use the [runnable example](examples/hybrid.json) to try the syntax without private references. Existing storyboards keep their current meaning.

```json
{
  "duration": 32,
  "starter": "wolf1.png",
  "resolution": [1792, 1008],
  "style": "Surreal cinematic realism, fine detail and luminous mineral textures",
  "scenes": [
    {
      "seconds": 0,
      "prompt": "A midnight wolf with luminous teal fur and amber eyes",
      "elaboration": "The wolf blinks slowly"
    },
    {
      "seconds": 4,
      "prompt": "An intricate cobalt porcelain fractal",
      "transition": "morph",
      "reference": "fractal_ref_2.png",
      "elaboration": "The ridges unfurl into crystalline petals"
    },
    {
      "seconds": 16,
      "prompt": "A monumental blue crystal cavern, a winding pink river and two distant amber suns",
      "transition": "journey_inward",
      "camera": "Follow the glowing opening into the cavern",
      "elaboration": "Fly above the river as reflections ripple across the water"
    },
    {
      "seconds": 28,
      "prompt": "An immense valley of violet mountains beneath twin suns",
      "transition": "journey_outward",
      "elaboration": "Drift gently toward the distant horizon"
    }
  ]
}
```

Allow seconds and musical bars. Explain conflicts and protect chosen musical landmarks when easing. Keep masks, noise schedules and model-specific settings out of the ordinary writing experience. Advanced overrides should remain possible.

## Who decides what

| Participant | Responsibilities |
| --- | --- |
| Artist and optional authoring agent | Develop the concept and musical structure, describe scenes, prompts and actions, suggest transformations, review and revise. A future skill can package this guidance. |
| Engine | Validate timing, expand cues into shots, rank candidate images, select guides, choose conditioning and sampling, preserve overrides, manage cost and reuse, analyze movement and finish the film. |
| Generative models | Discover and elaborate imagery, synthesize transitions and animate scenes under engine direction. |

The artist can supply the storyboard directly. Avoid making a paid language model a prerequisite. Test five behaviors through production, including morph, journey inward, journey outward, elaboration and evolution. Distinguish successful art direction from evidence that an automatic rule generalizes.

## Discovery and production

1. **Plan.** Translate the story into timed shots with dependencies, including the intended return to the opening.
2. **Discover.** Generate or reuse candidates, rank them and propose ordered keyframes. A discovery run can finish here.
3. **Review, optionally.** Allow discovery or a separate review command to open a local browser. Scrub frames, compare candidates at full size, choose guides and a destination, preview the sequence and save locally. The director assigns guide times. To change a scene arrival, edit the storyboard. Show the automatic recommendation alongside the active choice. Restore it without rerunning discovery.
4. **Produce.** Resolve saved choices, validate timing, estimate cost and identify affected shots. Automatic operation can use suggestions directly. Directed operation honors saved selections. An artist can branch or revise one shot without discarding accepted material.
5. **Finish.** Carry motion through cuts, measure easing, preserve musical cues and assemble the film. Evaluate the loop and the complete journey with the artist.

Keep the storyboard readable. Store recommendations, artist overrides and the resolved production record separately. A choice should identify its shot, guide time, source frame and image digest. Reopening a review must restore the selection. Flag missing or changed candidates before production. Saving choices should never submit a render. A useful first review test is replacing one forest guide, restarting the tool, and seeing exactly which shots need to change.

## Timing across shots

The director assigns selected stills across the entire transformation. For an eight-second change with four selections after the start, the guides arrive at frames 64, 96, 128 and 192. One shot ends at frame 96 and the next begins from the model’s actual arrival. The elapsed times are about 2.67, 1.33, 1.33 and 2.67 seconds. With too few images to show a rise and release, the director prioritizes shot boundaries. It never repeats a still to fill the gap.

The current runner, receipt verification, assembly and recovery all assume 96 displayed frames and one handoff frame. A continuous eight-second take would require 193 frames in the video and audio latents plus matching changes to that pipeline. The four-second forest tests sampled up to 42,679 MiB on the GPU. Test memory and cost separately before proposing longer jobs. The existing estimates apply only to four-second takes.

## Evidence for generalization

Compare the automatic forest selection with the artist’s pick. Record where manual direction still matters. After the two-minute production, try unrelated imagery and a different story without changing engine code. Track continuity, image quality, manual interventions, reuse, compute and total time. Audit the complete dependency chain before making commercial claims.
