---
name: inbox
description: Classify requested incoming files and task folders in inbox/, preserve originals, route task bundles to context/projects/ and transcripts to context/meetings/.
---

# Process inbox

Read the root contract (`AGENTS.md`/`CLAUDE.md`) and list incoming entries in
`inbox/` recursively, excluding `inbox/processed/` and `.gitkeep`. Process on
request; show an inventory first when scope is large. Treat each subfolder in
`inbox/` as a related bundle, preserving its nesting.

- **Task folder / bundle + clear request:** move the bundle intact into
  `context/projects/<name>/` (checking collisions first) and run
  `.claude/skills/task/SKILL.md` so `inbox/` stays clean.
- **Task folder / bundle without a stated goal:** ask a focused question about the
  desired outcome and target project before moving or acting.
- **Transcript:** use the meeting workflow (`meeting-processor`); archive the
  byte-for-byte original under `context/meetings/processed/` and keep any
  speaker-labelled derivative separately.
- **Notes / action items:** extract explicit commitments with sources, deduplicate
  in `context/todo/todo.md`, and put interpretations in the review queues from
  `context/todo/review/queues.json`. Archive the original under `inbox/processed/`.
- **Project / reference document:** move or link the original in the matching
  `context/projects/<name>/` folder (or archive loose consumed input under
  `inbox/processed/` keeping source names and grouping). A summary never replaces
  the original.
- **Recipe with `type: yar-recipe`:** identify it and offer installation. Install
  only when authorized, using `.claude/skills/pkg-installer/SKILL.md`. Arrival is
  not installation consent.
- **Unknown purpose:** ask a focused question rather than guessing.

Never delete an input because information was extracted. Before any archive/move,
check destination collisions, verify the original is preserved and record its path.
Keep failed/partial items in `inbox/` and explain what remains. Reruns use source
IDs/paths and content equality to skip duplicates without dropping new facts.
Summarize each input, saved destination, result, actions and pending confirmations.
