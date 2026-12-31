# Preview a transition from saved images

This offline experiment suggests a destination image and places guides between that image and the opening. It reads existing recursive frames and uses the installed CPU scene matcher. It does not call a video model, change render defaults or upload inputs. The private input list is for research. Artists keep using the [scene storyboard](storyboards.md).

## Try it locally

In a Python environment with the scene matcher installed, save a JSON file like this beside a sequence of images. Paths are relative to that JSON file. Include every consecutive discovery image from the opening through the end of the search.

```json
{
  "first": 18,
  "fps": 4,
  "outgoing": "glazed panels",
  "destination": "a desert plain with stone pillars",
  "sources": ["18.png", "19.png", "20.png", "21.png", "22.png"]
}
```

For a moving camera, add `"camera_plan": "plan.json"` using the original full list of per-frame cues indexed from zero. Without that file the analysis assumes a fixed camera. The optional settings `frames`, `stride` and `max_guides` default to 96 playback intervals, eight-frame alignment and at most six guides. At 24 fps this places the last guide at the four-second boundary.

Run these from the repository root. The second command replaces the proposed arrival with discovery frame 21 and saves a separate plan. Use new output names for each experiment.

```bash
python -m tools.keyframe_plan study.json suggestion.json
python -m tools.keyframe_plan study.json chosen.json --pin 21
```

## Review the choice

- `live_choice` reproduces the existing hold search on the supplied window, using its camera cues and two descriptions. It does not replay earlier generation or infer bridge prompts.
- `candidates` lists up to three images. The experiment ranks the scene description match and the existing visual score equally, favors consecutive matches, then seeks visually different alternatives. Similar images can still appear.
- `needs review` means no pair of consecutive images confirmed the target. Inspect the frames before choosing one. Even a confirmed match can miss the intended composition.
- `guides` lists saved image paths, checksums, source numbers and playback positions. The planner keeps both ends and removes redundant intermediate views using image embedding distances. An unusual but unattractive frame can survive this filter.
- The reference rhythm gives the opening time, concentrates changes near the middle and eases away. Six images over 96 intervals map to 0, 32, 48, 56, 72 and 96. Other counts and durations resample the same interval proportions and respect the playback grid. This is an experimental starting point.

Keep the output private because it contains local paths. A saved plan is an inspection artifact. The production CLI does not yet consume it.
