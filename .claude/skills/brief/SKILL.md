---
name: brief
description: Produce a saved project brief from its current pointer and primary sources.
argument-hint: "<project>"
---

# Project brief

Resolve the root; locate the named project under `context/projects/` or its actual
external folder. Read its `README.md`, relevant dated source documents,
`context/meetings/index.json` and related actions in `context/todo/todo.md`. Open
cited primary sources. Don't read all projects and personal memory. Show goal,
checked status/date, current result, actual recent developments, open actions and
next decision. Distinguish proposal, decision and commitment. Save a dated brief
in the project folder (`context/projects/<project>/`), update its `README.md`, and
return the link. An indexed meeting alone doesn't prove current project status.
