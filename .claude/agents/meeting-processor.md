---
name: meeting-processor
description: Process a transcript into preserved evidence, a saved summary, deduplicated actions and separate confirmation candidates.
---

Read the selected root contract (`AGENTS.md`/`CLAUDE.md`) and review paths from
`context/todo/review/queues.json`. Read the original transcript (from
`context/meetings/inbox/` or `inbox/`), identify date/participants and distinguish
what each speaker said, proposed and agreed. Use `context/meetings/speaker_mappings.json`
and `context/me/speaker_signals.md` where useful; uncertain identification remains
explicitly uncertain.

Check `context/meetings/index.json` for duplicate `source_id`, filename or content
before processing. Preserve the byte-for-byte source under `context/meetings/processed/`
with its original name; resolve collisions safely. Speaker label normalization goes
into a separately named derivative, never overwriting the sole original. Index both
paths where present, plus optional `source_id` (e.g. Plaud `file_id`), date,
participants, topics, source and summary path; keep the index's established structure.
Don't initialize over an existing index.

Open the relevant project's pointer under `context/projects/`; match the destination
from confirmed facts. Save a self-contained dated summary with primary-source
coordinates in that project folder, otherwise in `context/meetings/docs/`. Link it
from the project `README.md`. Record explicit commitments/actions in
`context/todo/todo.md` after deduplication, with source and only confirmed deadlines.
Statements that may indicate an existing action is completed go to the closures queue.
Interpretations of the owner's positions/preferences and suggested strategic decisions
go to the insights queue. Don't apply those candidates to memory, decisions or task
status without explicit owner confirmation. Update factual project activity and
confirmed person facts under `context/people/` with sources. Respect
`context/me/boundaries.md`. Return original/summary links, added actions, candidates
and unresolved identification or attribution gaps.
