# Milestone 15 | Selecting an engine

[Development journal](../development-journal.md) · [Current project context](../project-context.md)

## Milestone 15 (#109) - Select the engine once

The successful creative trial used the V2 runtime plus a local renderer. Treating that combination as a released engine would make a render depend on uncommitted edits. Custom jobs now resolve the registered image before upload and use its renderer. Only explicit development jobs overlay checkout code. The existing V2 default rejected a private bundle before upload as expected. A live release trial awaits a compatible candidate in #111.
