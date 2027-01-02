# Development journal

[Current project context](project-context.md) · [v2.0.0 release](journal/milestone-26.md#v200-released) · [Milestone 25 handoff](journal/milestone-25.md#authoring-after-v2)

Choose the question you are investigating. Each file preserves the observations and uncertainties recorded at the time. The earliest experiments predate milestone numbering. Later entries are grouped by milestone, and authoring follows the v2 release in the work plan.

## Early experiments and tooling

| Notes | What we learned |
| --- | --- |
| [From video experiments to recursive images](journal/origins.md) | A controllable feedback loop made long journeys possible. It also amplified small errors. |
| [Motion and musical structure](journal/music.md) | Denoise envelopes, camera easing and a separate effects pass let changes land on musical cues. |
| [Material, color and light](journal/references.md) | Redux and luminance correction shaped the ceramic world of *Miles From Mars*. |
| [Engineering automation trials](journal/automation.md) | The issue-driven trials exposed gaps in approval, recovery and verification. The experimental integration was later removed. |
| [First Modal deployment](journal/modal.md) | A pinned Linux image and a persistent volume let a CPU job fetch weights directly from the source. |

## From local experiments to repeatable renders

| Notes | What we learned |
| --- | --- |
| [10 · CPU rehearsal](journal/milestone-10.md) | Check model visibility and output storage before renting a GPU. |
| [11 · First GPU render and benchmark](journal/milestone-11.md) | Warm frames were faster on the L40S. Startup dominated the short trial. |
| [12 · Pinning the engine](journal/milestone-12.md) | A running render needs a fixed release even when the default changes. |
| [13 · Side-by-side releases](journal/milestone-13.md) | The Redux candidate could be promoted while earlier jobs kept their original engine. |
| [14 · Consolidating workflows](journal/milestone-14.md) | The deployment workflows replaced a collection of one-off trials. |
| [Private inputs and the first remote CLI](journal/private-renders.md) | Bundle checks and a matched storyboard helped isolate the effect of fixed seeds on the first long render. |
| [15 · Selecting an engine](journal/milestone-15.md) | Pinning the renderer removed a dependency on unpublished local changes. |
| [16 · One storyboard for two targets](journal/milestone-16.md) | Matching local and remote plans preserved the same creative settings and finishing cues. |
| [17 · Rehearsing the V3 candidate](journal/milestone-17.md) | The deployment and private client needed independent authentication. |
| [18 · Everyday rendering and wolf studies](journal/milestone-18.md) | WSL, cost estimates, reconnection and cleanup supported longer runs. Wolf tests exposed texture loss after scene changes. |

## Finding and keeping a scene

| Notes | What we learned |
| --- | --- |
| [19 · Scene discovery and stabilization](journal/milestone-19.md) | A detailed frame could be the wrong destination. Scene checks and generative holds kept strong compositions alive. |
| [20 · Deploying the scene engine](journal/milestone-20.md) | CPU CLIP traveled with the worker. The same storyboard could still produce different compositions. |
| [21 · Branching from an existing frame](journal/milestone-21.md) | Preserve the approved prefix and test new seeds or prompts only after the cut. |
| [22 · Why sharper fractals lost detail](journal/milestone-22.md) | Matched continuations separated camera magnification from generated structure and motivated a different approach. |

## Hybrid production and authoring

| Notes | What we learned |
| --- | --- |
| [23 · Z-Image discovery and LTX animation](journal/milestone-23.md) | Recursive stills found the compositions. Concentrating guides around a change helped LTX connect them. |
| [24 · From a two-minute loop to a second film](journal/milestone-24.md) | *Porcelain Passage* shaped the director and finishing tools. *The Dreaming Leviathan* tested them on new material. |
| [25 · Agent-assisted authoring](journal/milestone-25.md) | The artist owns taste and approvals. The agent explains choices. The engine owns execution. The first reader exercise is pending. |
| [26 · Shipping v2.0.0](journal/milestone-26.md) | The tested worker became the hybrid default. The release ZIP links the application to the exact candidate. |

## Adding evidence

Add the question, settings or revision, observations, interpretation and next decision to the relevant milestone. Keep private artifacts outside Git. For a new milestone, create its file and add one row above. See the [original entry template](journal/origins.md#ongoing-entry-template).
