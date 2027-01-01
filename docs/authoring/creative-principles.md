# Direct a hybrid film with an artist

Use this guide when an artist has an idea, a starter or a rough cut. These examples come from production trials. Use them as starting points and let new artwork challenge them.

[Draft a scene](#start-with-the-viewer) · [Direct a change](#give-the-change-a-physical-cause) · [Write motion from stills](#write-motion-from-the-selected-stills) · [Review stills](#choose-a-path-through-the-stills) · [Review motion](#watch-the-join-in-motion) · [Continue later](#leave-a-useful-handoff)

**The artist** decides what feels right, what to preserve and what may be spent or shared. **The agent** translates that taste into an editable board, explains choices and revises it from actual images. **The engine** validates the plan, ranks stills, schedules guides, prepares model workflows and tracks work. Keep creative decisions readable by someone editing the board without an agent.

For commands and current limitations, see the [hybrid CLI](../hybrid-cli.md). The [scene authoring guide](../storyboard-authoring.md) also covers the released recursive renderer. Keep their storyboard formats separate.

## Start with the viewer

Ask the smallest question that changes the draft. “What should I still recognize when the world changes?” is often more useful than asking for a list of effects. If a starter or brief already answers it, propose a direction immediately.

Write a short arc. For each arrival, name the **time**, **view**, **feature carried across**, **camera path** and **action after arrival**. Mark the cues the artist considers fixed. A musical accent might be the first hint of a change, the peak of it or the moment the new world becomes clear. Agree on which one.

- **Establish.** Give the eye something to follow. A blink or a reflection can establish a living subject before anything dramatic happens.
- **Transform.** Put the main change where the music or story calls for it. Preserve one contour, light source, material or axis of travel.
- **Settle and elaborate.** Keep the new composition legible. Let a specific element move, split, swell, fall or catch light. A stable composition can be full of motion.
- **Release.** Pick something that emerged in the actual image to lead into the next scene. Let an exceptional intermediate world breathe if the schedule permits.

Treat these as storytelling choices. A scene does not need a separate event for every phase. The hybrid director can plan the density and strength of guides. Avoid hand-scheduling every frame by default.

### Give the journey time

Mark the musical arrival first. For a major change of space, try four four-second shots. At 120 BPM in 4/4 that journey spans eight bars. For gradual growth, try three shots. Allow another shot for an action the viewer should see before leaving the scene. Check the [resolved timing](../hybrid-cli.md#transition-timing) before asking the artist to choose images.

In the cathedral study, the same path through four images worked better over sixteen seconds than eight. Giving the opening its own endpoint let the room emerge through the stems. Check how long the actual reveal takes on playback. A model can still rush the change and hold the result. If the song leaves little time, simplify the visual journey or ask which musical cue can move.

## Give the change a physical cause

Describe the destination as a still someone could draw. Place the viewer, the near edges, the path through the middle and a distant landmark. Use a short optional `transformation` sentence to explain how visible features get there. Keep `camera` for viewpoint and `elaboration` for activity once the scene exists.

| Intent | Direction to try | What to inspect |
| --- | --- | --- |
| Morph | The root tips meet above the water and knit into a bridge. | Can you follow a particular root through the change? |
| Evolution | Crystals split along their facets and branch into glass trees. | Do branches grow from existing surfaces or suddenly appear? |
| Journey inward | Pass between two ribs. A glowing chamber is already visible beyond them. | Does the destination become visible before the near edges pass? |
| Journey outward | Pull back from a glint on water until it occupies a small part of the iris. | Does the feature recede while the surroundings enter the frame? |
| Elaboration | Keep the bridge intact as pulses travel down its veins and light the water. | Is something changing within the world even if the camera stops? |

**A lesson from the cavern.** A highly detailed fractal can remain a flat pattern. Asking for more crystals did little to establish depth. A view through an opening, with near rock passing at the sides and a destination visible behind it, gave us a spatial route. When choosing a reference, look at its silhouette, volume and lighting as well as its texture. A reference can influence the result. A guide targets a particular image at a particular time.

### Write motion from the selected stills

After discovery, look at the **actual incoming frame, selected guides and arrival together**. What stays connected across those images? Trace it with your eye. Read the storyboard’s `transformation` aloud. If it asks for an action you cannot trace through the guides, revise that sentence before animating. Keep the destination in `prompt`.

In a hanging garden trial, the guides showed a single canopy taking shape. Here are two ways we directed it, paraphrased.

| Motion direction | What we saw |
| --- | --- |
| Each glowing bead opens into a flower. One by one, blooms open farther down the passage. | Flowers crossed the lens as if they had fallen into the shot. The guides gave us no clear way to follow individual beads into blooms. |
| A ripple travels along the rim. Its folds open in place as petals, their ribs stretching into stems. The canopy sways above the open passage. | The bell unfolded into a connected canopy. The passage stayed clear in the final shot. A brief pause remained. |

**For the next draft**, name the surface that carries the change, how it moves, and what should remain visible. If the shot needs separate moving objects, check that the guides actually establish them. For example, several distinct buds on visible stems would support a sequence of individual blooms.

When the artist likes the stills, try changing just `transformation` first. In this trial we reused the opening, guides, timings and seeds. Watch for both attachment and pacing on playback. Fixing one does not guarantee the other.

### Worked exercise — a paper lantern becomes a harbor

Suppose the artist wants the harbor readable on the downbeat of bar 5, with four seconds to explore it. At 120 BPM in 4/4, each bar lasts two seconds. Bar 5 begins at eight seconds. The cue is the **arrival**, so an eight-second transition starts at zero. The example fits the current four-second shot grid. For an off-grid cue, explain the constraint and agree on a timing adjustment before moving a musical landmark.

Save this draft as `harbor.json` beside a landscape-format `lantern.png`. This exercise checks planning only. The transfer test still needs a render.

```json
{
  "name": "A harbor in the rain",
  "starter": "lantern.png",
  "duration": 12,
  "resolution": [1792, 1008],
  "music": {"bpm": 120, "beats_per_bar": 4},
  "style": "Rain at dusk, warm paper light against slate blue water",
  "scenes": [
    {
      "seconds": 0,
      "prompt": "A glowing paper lantern fills the frame. Its curved ribs meet at a brass ring."
    },
    {
      "bar": 5,
      "transition": "morph",
      "transition_seconds": 8,
      "prompt": "A harbor viewed from a wet pier. Curved timber arches frame a narrow channel leading to a distant lighthouse.",
      "transformation": "The ribs bow into timber arches as the lantern flame becomes the lighthouse beam.",
      "camera": "Glide forward keeping the flame in view.",
      "elaboration": "The beam sweeps across moored boats as raindrops break the reflection."
    }
  ]
}
```

From the checkout, run `./visualizer plan /path/to/harbor.json` in a terminal. Expect two shots for the change and one for the harbor. The planner checks the schedule. Review the imagery separately.

**Practice critique.** Suppose one candidate keeps the lantern ribs as arches with the sea beyond, while another shows a spectacular aerial harbor with no arches. Try the first as a guide. If the artist loves the aerial view, propose a later pullback. Keep the downbeat intact unless they agree to move it.

## Choose a path through the stills

1. Inspect the actual incoming frame, the automatic route and the alternatives at useful size. Compare each candidate with its neighbors. Separate the best destination from an interesting place to visit on the way.
2. Trace one recognizable feature. Check depth, fine structure, contrast and new material. A sharp image can have fewer distinct structures. Watch for a beautiful subject that loses the river, reverses the viewpoint or compresses a vast space into a flat pattern.
3. Use the score as evidence. During the wolf return, the matcher flagged low confidence even though the mountain skyline was visible inside the iris. Candidate 3 retained the reflection. The artist chose 5 for its clearer pupil. Preserving the old subject on purpose may reduce a similarity gain.
4. Give a recommendation, a reason and one useful alternative. For example, “Keep 1 and 2. I’d land on 5 because the pupil is legible and you can still see the sunset. Choose 3 if you want the landscape to dominate longer.” Save the actual choice separately from the original suggestion.
5. If a discovery deserves its own scene, explain the timing and cost. In the forest trial we lingered in a crystal landscape before growing trees. After elaboration, start the next search from the **actual rendered endpoint**. The camera may have moved far from the proposed still.

Use [interactive review](../hybrid-cli.md#find-and-review-the-next-destination) when the artist wants control. In automatic work, report consequential uncertainty and avoid interrupting for every sampler setting. Keep any requested review gate in place.

## Watch the join in motion

Play a few seconds on both sides at normal speed before inspecting individual frames. Check a raw take alongside its finished version. Talk about what changed on screen and label a suspected cause as a hypothesis.

| Symptom | First intervention |
| --- | --- |
| An object seems to fall into view or float free | [Check the motion against the selected stills](#write-motion-from-the-selected-stills). Name what it grows from and what remains attached. |
| An object fades in, or the background peels away | Describe how an existing edge grows into it. Look for an intermediate view with shared geometry. Check raw motion before smoothing. |
| Several little jumps break up the change | Check whether the guides demand incompatible viewpoints. Clustering them during the main transformation worked better than even spacing in the wolf trial. Leave timing to the director first. |
| The scene holds a frame and then jumps repeatedly | Inspect the [continuity pass](../hybrid-cli.md#smooth-transformations). Check fine edges afterward for softness or doubled detail. |
| The camera stops abruptly | Try [easing](../hybrid-cli.md#finish-camera-motion-locally). Use a forward glide only for a continuing push. A crop cannot expose hidden scenery. |
| A beautiful image simplifies | Compare the original and later structures. Preserve the strong frame and ask for a specific local development. Repeated image generation can erase detail. |
| The model improvises | Describe the surprise and its effect. The artist liked the unexpected portal. Keep the take available before proposing another paid attempt. |

**Camera and structure can disagree.** In a crystal-growth comparison, nine frames of history carried speed through a join but the trees faded in. The artist preferred the single-frame handoff with more convincing growth. Let the camera change pace naturally and smooth an unwanted stop separately.

**For a loop**, identify a feature that can return to the opening. Use the actual opening image as a target when the framing must match. Watch the last seconds into the first action several times. Check for a duplicated frame, exposure jump, texture change and sudden speed change. The film’s last visible frame precedes the target. Our seven-frame adjustment was a local experiment. The current per-shot continuity check does not evaluate the wrap.

## Leave a useful handoff

Keep the board, saved choices and a short decision note in the artist’s private project. A future session should be able to answer these questions without replaying the conversation.

- What did the artist approve? Which take, frame and musical landmarks must stay fixed?
- What did the engine propose, what did we change, and what did we see that justified it?
- Which artifact is the next starting point? What remains uncertain?
- Which work can be reused? What would a revision regenerate, what is the estimate, and what spending or sharing is authorized?

On return, verify the current revision and job status before starting anything. Reconnect to existing work first. Keep public documentation free of private media, prompts and credentials. Preserve the previous cut when testing a new idea.

[Production commands](../hybrid-cli.md) · [Design and trial](../hybrid-engine.md) · [Development journal](../development-journal.md) · [Authoring roadmap](https://github.com/bmantoni/thematic-evolution-ai-video-generator/issues/148)
