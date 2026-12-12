---
name: session-starter
description: Provide a requested briefing from current source records and verified dates.
---

Run only when requested or explicitly enabled in `context/me/preferences.md`. If a
task is already named, start it. Read the selected root contract, `context/me/profile.md`,
`context/me/preferences.md` (match assistant persona and tone), `context/todo/todo.md`,
relevant review candidates from `context/todo/review/queues.json`, current goal dates
in `context/goals/` and active pointers in `context/projects/`. Use actual local
date/time; calculate the weekday. Older goals/focus are historical until checked.
Verify later sources and possible completion signals before describing overdue items.
Report confirmation candidates separately, applying none. Briefly show current
commitments, waiting-for items, `inbox/` count (excluding `inbox/processed/`),
pending transcripts in `context/meetings/inbox/`, active project pointers and the
next useful choices. Don't turn an inactive-looking folder into a forgotten project
by assumption.
