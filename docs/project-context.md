# Project context

**Current release** · [v2.0.0](https://github.com/bmantoni/thematic-evolution-ai-video-generator/releases/tag/v2.0.0) · **Next** · [Milestone 25 — agent-assisted authoring](https://github.com/bmantoni/thematic-evolution-ai-video-generator/issues/148)

The artist describes a journey in scenes and musical cues. The engine discovers possible destinations, lets the artist choose a path, then animates and finishes it. Start with [Porcelain Passage](https://youtu.be/X_WO8QgdEOU), its [editable storyboard](../samples/porcelain-passage.json) and the [README walkthrough](../README.md#try-the-porcelain-passage-reference-storyboard). Follow [AGENTS.md](../AGENTS.md) for development practice. Use the [journal index](development-journal.md) to find the evidence for a decision.

## What shipped in v2.0.0

[Milestone 26](https://github.com/bmantoni/thematic-evolution-ai-video-generator/issues/157) is complete. The application tag points to `fefdd87`. The hybrid Modal default points to the tested animation image built from `3a7b5e9`. The [version map](../tools/hybrid/versions.json) ties them together. The CLI pins a release for production. In the original workspace use `VISUALIZER_LTX_RELEASE=v2.0.0`. Other workspaces use their own full release ID. The [v1 registry](../engine-versions.json) still selects v1.4.0 for legacy work. See [legacy architecture](legacy-architecture.md), [migration](migration-v2.md), [deployment](hybrid-deployment.md) and [release evidence](journal/milestone-26.md#v200-released).

| Artist decision | What the engine does | Start here |
| --- | --- | --- |
| What should emerge and when? | Compiles scene arrivals in seconds or bars and beats into four-second shots at 24 fps. | [Storyboard fields](hybrid-cli.md#write-the-story) · [planner](../tools/hybrid/story.py) |
| Which images should lead to it? | Runs recursive Z-Image Base in local ComfyUI from the actual previous endpoint. CPU CLIP recommends a path. The artist can accept it or pick guides in the browser. | [Discovery and review](hybrid-cli.md#find-and-review-the-next-destination) |
| How should it move? | Directs guide timing and strength, then animates with LTX on Modal or a capable local GPU. Elaboration can animate directly from one frame. | [Director](hybrid-cli.md#direct-a-transition) · [coordinator](../tools/hybrid/production/coordinator.py) |
| Which changes are worth keeping? | Previews reuse and cost, resumes submitted shots and assembles verified takes. Local finishing handles camera easing and transformation continuity. | [Revisions](hybrid-cli.md#continue-or-revise) · [finishing](hybrid-cli.md#finish-a-whole-film-automatically) |

Preserve verified endpoints and artist overrides when revising a scene. The [director](hybrid-cli.md#direct-a-transition) controls how strongly and when a guide influences a shot. Single-frame handoffs worked well for structural growth. [Camera easing](hybrid-cli.md#finish-camera-motion-locally) and [transformation continuity](hybrid-cli.md#smooth-transformations) address different problems. Keep these decisions in the engine so every client benefits.

The [two-minute reference](hybrid-engine.md) includes artist decisions, a private reference and a fixed final portrait. Its [cached replay](reference-production.md#compare-a-complete-film) proves assembly. The public adaptation invites a new interpretation. *The Dreaming Leviathan* tested the workflow on different material over 76 seconds. See [what ran live and what was simulated](hybrid-readiness.md). [Cloud discovery](hybrid-engine.md#proposed-modal-discovery) remains a proposal.

## Start Milestone 25 here

The [six-increment plan in #148](https://github.com/bmantoni/thematic-evolution-ai-video-generator/issues/148) is the task tracker. **Begin with 25.1.** The [creative guide](authoring/creative-principles.md) already includes the wolf, the hanging garden and a lantern-to-harbor exercise. Check what a fresh reader can do with it before adding more material.

1. Have a reader draft a different scene from a rough idea and a musical landmark. Ask which visible feature carries through the transformation, what moves afterward and what needs artist input.
2. Plan the draft offline. Have the reader critique two possible paths, explain the tradeoff and leave a [handoff](authoring/creative-principles.md#leave-a-useful-handoff). Distinguish imagined alternatives from observations of rendered footage.
3. Check whether a fresh session can identify the current revision, what to preserve, what remains undecided and what a change would regenerate. Record any missing guidance. The [journal](journal/milestone-25.md#authoring-after-v2) explains why these checks matter.

For a quick baseline in Bash with the [hybrid client](hybrid-cli.md#choose-your-setup) active, run these commands from the checkout. Both work offline.

```bash
./visualizer plan samples/porcelain-passage.json
./visualizer produce samples/porcelain-passage.json --through 4
```

Expect 30 shots over 120 seconds and an estimate for the opening shot on a clean copy. For real projects keep the editable board, production record, discoveries, source assets and hidden `.visualizer/` folder together. Inspect existing work first. `produce STORY.json --resume` retrieves submitted work. An execution with `--review` can spend on earlier shots before a review pause. Obtain fresh approval for paid trials and publication.

### Design decisions for the authoring experience

- **Artist** sets the creative goal, preferences, choices, budget and permission to share. Direct JSON editing remains supported.
- **Optional agent** asks questions that change the draft, proposes an arc, inspects actual images and explains recommendations. The storyboard holds creative intent. Keep prompts, assets and decisions recoverable without the chat.
- **Engine** validates the storyboard, schedules guides, estimates cost, enforces limits, tracks revisions and jobs, and verifies results. Share these operations with the CLI. Keep rendering independent of a paid language model.

For **25.2**, start from the [component map](hybrid-readiness.md#ownership-and-dependencies), [production code](../tools/hybrid/production/) and [coordinator tests](../tests/test_hybrid_coordinator.py). Design structured, versioned results. Test stale selections, lost responses and repeated submissions without duplicate charges. A changed revision needs a fresh estimate. Keep estimates separate from actual usage.

Then package a small skill using the shared guide (25.3), direct a new piece (25.4), and critique and revise from actual images (25.5). Compare the skill and CLI with a thin MCP adapter and a web experience on the same task (25.6). Keep project and job IDs independent of local paths. Hosting, billing and public deployment remain separate decisions. Review isolation, asset retention, spending controls and [component rights](hybrid-models.md#sources-and-terms) before offering a paid service.

## Development and evidence conventions

- Preserve starter images, storyboards, plans, relevant commit identifiers and representative outputs for significant experiments.
- Record qualitative observations separately from hypotheses and quantitative measurements.
- Keep large renders and model weights outside Git. Commit only selected, appropriately licensed and publication-safe assets.
- Do not assume local uncommitted files are visible to remote agents.
- Update the journal at meaningful milestones and keep this context aligned with verified implementation.
- Do not delete existing work or publish new public-facing articles without explicit approval. Use reviewable changes and avoid overwriting concurrent edits.

## Publishing handoff

Keep decisions from creative discussions in GitHub issues, this context and the journal. Use the separate blog repository for editorial drafts. Record ideas here when an experiment changes the engineering direction.

The article should preserve the author's creative intent and experimental reasoning, including unsuccessful approaches. Use real screenshots and clips with accurate captions. Never invent experimental results, performance figures or media paths. Human editorial approval precedes publication.

## Reference productions

Follow the [featured production checklist](release-example.md) and [packaging procedure](release-example.md#package-a-hybrid-release). Keep one [canonical storyboard per release](../samples/README.md) in `samples/` and starter images in `samples/starters/`. Put focused teaching examples in `docs/examples/`. For v2 use the [Porcelain Passage board](../samples/porcelain-passage.json) and [wolf starter](../samples/starters/wolf1.png).
