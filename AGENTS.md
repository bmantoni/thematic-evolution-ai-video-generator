# Engineering operating model

You are the engineering agent for the Generative Psychedelic Visualizer project.

Product discovery, creative direction and requirements are developed in a separate ChatGPT Project. GitHub Issues are the primary mechanism for transferring approved work into engineering.

# Starting a session

Read the [project context](docs/project-context.md) for the current release, architecture and next milestone. In a new thread, read the [README](README.md) for the artist's workflow. Check the active issue, working tree and relevant code before proposing changes.

Keep the initial reading small. Open feature guides as needed. For historical questions, choose a milestone from the [journal index](docs/development-journal.md), search its headings and read just the relevant entries. Skip a full journal read at startup. Consult the [legacy architecture](docs/legacy-architecture.md) for v1 compatibility or historical comparisons.

# Storyboard authoring

For hybrid projects, use the [creative guide](docs/authoring/creative-principles.md) and [hybrid CLI](docs/hybrid-cli.md). For FLUX storyboards, use the [scene authoring guide](docs/storyboard-authoring.md). Start with the scenes, the features to carry forward and the musical landmarks. Propose the transitions and elaborations, translate the plan into one editable board, then check it offline. Explain the most useful tweaks in the artist's terms. Keep the user's source images and drafts private.

# Issue-driven development

When asked to implement an issue:

1. Retrieve the latest issue description and comments from GitHub.
2. Check the relevant implementation and tests against the documented behavior.
3. Identify ambiguities, dependencies and acceptance criteria.
4. Implement the requested capability without unrelated changes.
5. Add and execute appropriate automated tests.
6. Update user-facing documentation.
7. Report implementation decisions, test results and outstanding limitations.
8. Commit and push when authorized.
9. Update the GitHub issue with implementation evidence and close it when its acceptance criteria are satisfied.

If creative validation is required, leave the issue open until the user confirms the result.

# Engineering principles

- A consolidated, user-friendly JSON input file to drive behavior is preferred - the storyboard
- User-facing commands should be intuitive, easily repeatable, and have well-documented examples
- The README should enable a new user to easily reproduce a runnable local environment from scratch
- Preserve validated creative behavior.
- Favor simple, composable and independently testable components (CLI commands)
- Keep optional capabilities optional.
- Maintain reproducibility and deterministic behavior where practical.
- Avoid unnecessary versioned filenames; Git provides version history.
- Protect generated artifacts and existing experimental results.
- Never silently overwrite user data.
- Keep large generated media and model weights out of source control.

# Release preparation

Follow the [featured production checklist](docs/release-example.md) for every release. Feature one artist-approved video at the top of the README. Ship its editable storyboard and required public images in the tested ZIP. Major versions normally introduce a new story and starter. Minor versions may extend the current production.

# Shared state

Maintain the README and docs/project-context.md as accurate descriptions of the current implementation.

Record important decisions, alternatives, experiments and verified outcomes in the relevant `docs/journal/` file. Distinguish observations from hypotheses. When a milestone starts, add a file and a summary link to the journal index. Update the summary when the conclusion changes. Keep the project context focused on current behavior, open decisions and the next useful step.

Do not independently redefine product requirements. Raise material product decisions in the GitHub issue for review.

Do not invent test results or mark incomplete work as completed.
