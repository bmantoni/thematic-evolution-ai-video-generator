# Author a storyboard together

Start with what the viewer should notice. The artist describes the scenes, what should survive each change, and where the music turns. The agent proposes the timing and settings, writes one editable `board.json`, checks it, and explains the few edits most likely to matter.

[Plan the scenes](#plan-the-scenes) · [Compose the destination](#compose-the-destination) · [Work through an example](#eight-bars-from-a-wolf-to-a-forest) · [Choose controls](#choose-controls-by-intent) · [Time the music](#put-the-music-on-the-timeline) · [Check the draft](#check-and-hand-off-the-draft) · [Revise a take](#revise-a-take)

For a hybrid film, use the [creative guide](authoring/creative-principles.md) to plan the arc, judge the proposed images and revise a transition. See the [hybrid CLI](hybrid-cli.md) for its storyboard format and commands.

## Plan the scenes

Use the artist's existing notes, starter and track information. Ask only for missing choices that would change the draft. A useful opening question is **“What should the first scene become, and what do you want to recognize on the other side?”**

- **Opening.** Identify the subject, composition and one detail worth protecting. Ask whether the starter should appear exactly as supplied or begin evolving immediately.
- **Journey.** Where should the viewer end up? Offer a shared shape, color or movement to connect scenes. If the artist gives only a starting image, suggest two destinations and explain how each could grow from it.
- **Pacing.** Identify the big changes, moments to linger, and one small action within each settled scene. Ask which musical moments should carry a reveal, a buildup or a quiet stretch.
- **Inputs.** Confirm length, starter, available reference images and intended engine. For music, gather BPM, beats per bar, first downbeat and significant section boundaries. Use seconds when no reliable grid is available. The renderer does not infer structure from audio.

Show a short scene plan in the artist's language before listing any settings. Include a time or bar, what changes, what remains recognizable, and a visual test for success. Mark assumptions. A scene plan belongs in the conversation or accompanying notes. The renderer reads ordinary timeline events.

| Phase | Creative decision | What the agent writes |
| --- | --- | --- |
| Establish | Give the viewer time to recognize a subject. | Hold the starter or begin with gentle generation and a clear focal point. |
| Transform | Give a familiar feature a new role. | Name the destination and the connection. Raise denoise and blend for a short window. Add a reference if the destination needs visual guidance. |
| Settle | Decide when the new idea has arrived. | Reduce change, clear an active reference, or hold a chosen frame. Check the candidate frame in a preview. |
| Elaborate | Let something happen inside the new scene. | Restate the features to keep and describe one local change. Keep the camera and palette deliberate. |
| Transform again | Carry one detail into the next world. | Start the next transition in time for the musical arrival. Repeat the cycle as needed. |

**Default for a new board.** Start from [three timed scenes](../samples/storyboard_wolf.json). Give each cue a time and a `scene` that names the destination. Put the connecting action in an optional `transition_prompt` on later scenes. For example, use “The iris opens into curling filaments” for the transition and “A cobalt spiral fills the frame” for the scene. For an optional `elaboration_prompt`, name the structure to preserve and one small action. For example, “Keep the stone arches and the two suns. Let their reflections ripple downstream.” If the artist leaves the action open, suggest one or omit the field. The engine reuses the scene description when omitted. It handles settling and release and keeps generating throughout. [See the scene workflow](storyboards.md#describe-a-scene-and-let-it-evolve).

For a major change, check whether [local destination matching](storyboards.md#check-whether-the-destination-arrived) is available. Keep the destination description short and distinct from the outgoing scene. CLIP sees up to 77 tokens including its start and end markers. It compares images against the destination, not the wording of the connecting action. If the artist wants to stay on one subject, consider an elaboration instead of a new scene.

Use an explicit hold when the artist wants the camera alone to move. Use the [manual adaptive window](storyboards.md#let-the-renderer-choose-when-to-hold) for precise experimental controls. Keep existing prompt boards intact unless the artist wants to try a different treatment. The example below shows the more detailed approach with exact holds.

## Direct a hybrid transformation

Decide what carries the eye through the change. For a forward journey, name an opening, the surface that passes close to the camera and what is visible beyond it. The camera can slow down, but a sudden halt makes small jumps easier to see. If the generated chapter loses forward travel, [try a continuous glide](hybrid-cli.md#carry-a-forward-glide-into-the-next-scene) before discovering the following scene. For a deliberate pause or pullback, keep the original framing.

For a [hybrid production](hybrid-cli.md#direct-a-transition), review the opening, middle and arrival images together. Look for a shared contour or material. If the physical connection needs clarification, write one short `transformation` sentence on the incoming scene. For example, “The thin edges of the open book split into veins that branch into leaves.” Keep it grounded in the actual images. When the path already reads clearly, leave the field out.

Leave time spacing, guide strengths and shot boundaries to the director. Use `camera` for the intended path and `elaboration` for action after arrival. Review the raw result for continuous edges, movement through the join and gradual changes of pace. Flag fades, sudden appearances or stops before finishing. No runtime captioning or extra model call is required.

## Compose the destination

**Describe the view the artist wants to arrive at.** A spiral can turn into a ring of crystals and still look flat. If the artist wants to travel into a landscape, give the new scene a different layout.

- **Viewpoint.** Where is the viewer looking from, and in which direction? Try looking out from inside a cavern through one opening.
- **Framing.** What belongs near the viewer or at the edges? Place quartz cliffs on either side and leave the center open.
- **Depth.** What leads the eye into the distance? Let a pink river wind from the rocky foreground toward a low sun on the horizon.

Put that view in `scene`. Use `transition_prompt` for the connecting action, such as the spiral stretching into arches. Once the view settles, use `elaboration_prompt` for a small change, such as ripples carrying light down the river.

In the [three-scene example](../samples/storyboard_wolf.json), the final scene puts those choices together. A shorter version would be “From inside the cavern, look through a single arch. Turquoise cliffs frame a pink river winding from the foreground to distant mountains at sunset.”

**If the old pattern persists**, try changing only the destination wording first. Keep the starter, seeds, camera and sampling settings fixed. Check whether the new layout appears and stays readable as it settles. If the artist wants the pattern to persist, carry it forward deliberately instead.

## Eight bars from a wolf to a forest

This is the manual alternative to the [automatic three-scene example](../samples/storyboard_wolf.json). Choose either storyboard. The table below explains the events in the manual file. It is optional reading.

**Example brief** — “Start with my teal wolf. Open its eye into a stone valley on the first drop. Let me see the little round rocks. Follow the river into a forest on the next phrase.”

[Open the complete example JSON](examples/wolf-valley-forest.json). Save it as `board.json` in a fresh folder. Copy [the included wolf](../samples/starters/wolf1.png) into that folder as `starter.png` or supply your own 16:9 starter. This storyboard needs no reference images. The timing has been checked. Use a short render to judge the imagery.

| Time at 120 BPM, 4/4 | Musical cue | Direction and review point |
| --- | --- | --- |
| 0–2 s | Bar 1 | Hold the wolf while the camera pushes in. Can you still see individual hairs? |
| 2–3 s | Bar 2 | Let teal fur curl around the amber eye. Keep the wolf recognizable. |
| 3–4 s | Bar 2, beat 3 | Open the ring into an arch. Aim to see the valley on the next downbeat. |
| 4–5 s | Bar 3 | Generate the arrival frame, hold it and add a brief bloom. Check that the valley has actually arrived. |
| 5–8 s | Bar 3, beat 3 | Let gold veins spread across the pillars. Preserve the pebble rim and pink river. |
| 8–11 s | Bar 5 | Leave room in the music. Let reflections travel down the river without a saturation accent. |
| 11–12 s | Bar 6, beat 3 | Turn the river into a trail and the arch into a canopy. |
| 12–16 s | Bars 7–8 | Let the forest settle, then introduce drifting pollen. Keep the luminous path visible. |

**What the artist can tweak first**

- **“Show the valley earlier.”** Move the bar 2, beat 3 prompt to beat 2. Keep the bar 3 accent where it is.
- **“That frame still looks like an eye.”** Move the generated hold to the first convincing valley frame or remove it for a scouting pass. Keep the musical accent on bar 3 by leaving its `effects` there. Move the elaboration cue if the new hold would cover it.
- **“Give the rocks more life.”** Change the bar 3, beat 3 prompt to “Thin cracks widen between the same round stones as gold light runs through them.” Keep the composition cues and compare the same seeds.
- **“Keep the valley for another phrase.”** Move the second transition and the following cues together. Extend `duration_bars` if the ending needs more room. Recheck recurring accents and exclusions.

## Choose controls by intent

These are starting points from the [wolf experiments](journal/milestone-18.md#a-starting-recipe-for-a-radical-change). The starter and feedback history strongly influence what happens. Keep the initial draft simple.

| Intent | Controls and starting points |
| --- | --- |
| Preserve a material while something moves | Try `denoise` 0.30–0.40 and `feedback_blend` 0.48–0.58. Denoise controls how freely FLUX reinterprets the input. Blend controls how much of that proposal enters the next frame. New partial blends automatically protect fine texture. |
| Break out of the previous theme | [Compose the new view](#compose-the-destination) before increasing strength. The wolf trial used 0.78 denoise and 0.92 blend for one second, then stepped down. Return to gentler settings after the change. [Tuning guide](../LEGACY.md#tuning-guide) |
| Settle after a strong cue | Use explicit steps for precise timing or enable [adaptive denoise](../LEGACY.md#adaptive-denoise) for decay above a threshold. An explicit denoise event restarts decay. A prompt alone does not. `adaptive_denoise.hold_seconds` keeps denoise high while FLUX runs. |
| Stay on a chosen image | Use a [timeline hold](storyboards.md#hold-a-scene-while-the-camera-moves). `"hold": {"seconds": 1}` includes the frame generated at the cue. `"anchor": "starter"` inside the hold at zero skips generation from the first frame. The camera keeps moving. Put a fresh denoise cue at release if needed. |
| Steer with a visual reference | On a later `scene`, supply just `reference_image` for an [automatic pulse](storyboards.md#guide-a-transformation). For manual control, use [Redux](../LEGACY.md#optional-redux-visual-references) for a specific shape or material. For example, set `reference_image` to `"refs/arch.png"`, raise `reference_strength` over several cues, then set `reference_image` to `null`. Strength persists. A prompt-only transition needs no reference file. |
| Keep the starter palette | `scene` cues [match color and brightness automatically](storyboards.md#palette-and-brightness). Leave the values out unless the artist wants to override them. Explicit values persist across later scenes. |
| Let the palette evolve | Reduce `color_coherence` during a transformation. Set `"color_reference": "current"` **after** the new palette appears to sample the preceding completed frame. Use `"original"` to return to the starter palette. Try `luminance_coherence` around 0.12–0.15 for brightness drift. [Palette and brightness](../LEGACY.md#palette-control-and-consolidation) |
| Direct the camera | `zoom`, `rotation`, `pan_x` and `pan_y` apply per source step. Try zoom 1.004 for a gentle push. Zoom 1 stops zooming. Reset pan and rotation to zero when finished. [Camera easing](../LEGACY.md#camera-easing) smooths rate changes in seconds or beats. |
| Compare revisions | Keep the starter, base seed, source FPS, engine and camera fixed. `"seed_mode": "random"` gives a repeatable sequence from the base seed and frame index. `increment` steps the seed and `fixed` reuses it. A change early in the shot can alter every later frame. |
| Choose output quality | Start with a short [Low preview](storyboards.md#choose-a-size) using the highest suitable native starter. A common pairing is 4 source FPS and 24 output FPS with [RIFE](../LEGACY.md#neural-interpolation). Interpolation adds motion between source images. It cannot recover lost scene structure. |

Most generation settings persist until replaced. Write complete prompts at scene changes. Explicitly end reference influence and reset strong transition settings. Keep sampler settings at the workflow defaults unless the artist is experimenting with sampling. See the [full settings table](../LEGACY.md#storyboard-basics) for defaults and ranges.

### Put the music on the timeline

Use [unified storyboard version 2](../LEGACY.md#timing-and-schema) for a musical grid. Choose exactly one of `duration` in seconds or `duration_bars`. Each cue uses `seconds` or a one-based `bar` and optional one-based `beat`. Fractional beats are allowed. For a tempo change, map the section boundaries to seconds yourself. The grid uses a single BPM.

```text
seconds = offset_seconds + ((bar - 1) × beats_per_bar + beat - 1) × 60 / bpm
```

A positive offset delays bar 1 without extending the clip. Separate **when a transformation starts** from **when it should read clearly**. At 120 BPM the two-beat lead in the example gives FLUX four source steps before the downbeat. Check the result before pinning the arrival.

- **Scene changes** start on the first source frame at or after a cue. Camera and denoise envelopes follow their own timing. Other numeric changes are steps unless explicitly scheduled.
- **Accents** go in `timeline[].effects`. A post effect rounds to the nearest output frame. Use `hue_pulse`, `saturation_pulse`, `brightness_pulse`, `zoom_pulse`, `rotation_pulse` or `bloom_pulse`. Shape the peak with `strength`, `attack_beats` and `decay_beats`. For a peak on the downbeat, start any nonzero attack early. [Effect units and bloom](../LEGACY.md#modulation-configuration)
- **Feedback color** uses `"stage": "pre_flux"` only on hue or saturation pulses. Onsets round to the nearest source frame. The tint influences future generations. A held frame skips that processing. [Pulse stages](../LEGACY.md#pre-flux-and-post-render-color-pulses)
- **Recurring accents** go in `music.modulations`. Every two bars first fires at bar 3. In the example, `music.exclude_ranges` silences the recurring onset at bar 5. Bar 7 still fires. A manual accent can fire inside an exclusion and replaces the same recurring effect at that instant within its stage.
- **Audio** stays separate from the checked bundle. The grid schedules events without an audio file. See [local modulation](../LEGACY.md#unified-musical-storyboard) to add a master aligned to video time zero or revise post effects on an unmodulated video.

## Check and hand off the draft

For automatic scenes on Modal, [check the selected release](modal.md#automatic-scenes-on-modal) and confirm CPU CLIP is included. For local ComfyUI, use `./visualizer render --local --bundle "$bundle" --check` after setting the folder. If interpolation is enabled and the check cannot find RIFE, add `--rife /path/to/rife-ncnn-vulkan` with the actual executable path. Check the destination matching message in the same environment you will use to render. If you see “Timing and visual checks only,” [set up CLIP there](storyboards.md#check-whether-the-destination-arrived) to check the subject as well. If creating or checking a manifest, add `--local` to both `visualizer check` commands below.

1. Save a new [bundle](../LEGACY.md#2-prepare-a-folder-for-each-video) with one `board.json`, the starter and any named references under `refs/`. Use relative paths. Keep notes and private outputs outside it. For checked bundles, use explicit references and omit direct-script fields such as `output`. [Bundle limits](rendering-internals.md#private-preflight-limits)
2. Check the target. Use v1.4.0 locally or on Modal for scenes, guarded blending and holds. Modal v1.3.0 predates these features. Call out any compatibility issue before suggesting a different target.
3. Run the offline checks below from the repository root in Linux or WSL with the project environment active. Set `bundle` to the actual folder. If the folder already has a manifest, skip the command with `--create-manifest`. For revisions use a fresh folder. The last command prints the generation plan and effect counts for an enabled musical storyboard. Omit `--modulate` for a silent storyboard without enabled music.

```bash
bundle="$HOME/Videos/my-bundle"
./visualizer check --bundle "$bundle" --create-manifest
./visualizer check --bundle "$bundle"
python chain_flux.py --storyboard "$bundle/board.json" --modulate --dry-run
```

For the example, copy [the JSON](examples/wolf-valley-forest.json) as `board.json` alongside a 16:9 `starter.png` at least 1024 × 576. Expect 16 seconds, 64 source frames, 53 FLUX calls, 384 playback frames and three post effects. The starter hold skips eight calls. The generated hold skips three. A timing check cannot tell you whether the transformation landed.

**Return to the artist** with the scene plan, the editable file, any missing inputs, the check result, and two or three useful edits keyed to bars or seconds. Distinguish what was tested from the intended look. Keep rendering, uploads and spending separate from authoring.

## Revise a take

Ask **“Which frame would you keep, what should still move, and on which beat should it change again?”** Inspect the source PNGs either side of the cue. A high detail score can come from a new pattern or noise. Judge the specific structure the artist named, such as round stones around an arch.

- For a favorite source frame, divide its zero-based index by the source FPS. Frame 50 at 4 FPS is 12.5 seconds. For a completed CLI job, [branch after that frame](frame-analysis.md#choose-a-branch-point) to preserve the opening and its timing. Use the PNG as a starter when you want a new timeline.
- When changing the destination, check that the transition leads into it and the elaboration still makes sense. [Preview the revised prompts](frame-analysis.md#revise-the-next-scene) with the original seeds first. For manual controls, edit a separate storyboard copy. If easing would change a kept frame, show the artist the suggested earlier cut.
- If the scene drifts, simplify the elaboration prompt or shorten the strong transition. If nothing changes, shorten the hold, release a persistent reference, or raise one generation control at a time.
- If only a musical accent is wrong, revise the post layer using the original unmodulated video. For a prompt, hold, camera or pre-FLUX change, recheck the board and render a short revision before scaling up.
