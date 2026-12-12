---
name: demo
description: Create a separate fictional Yar workspace for demonstration without altering the owner's files.
---

# Isolated demo

Read the root contract. Run `python3 system/scripts/yar_workspace.py demo` from the
selected workspace. It prints the location of a new workspace under `demos/`. Open
that folder as a separate project, or explicitly set `YAR_ROOT` to that location
for the demonstration. All reads and writes of profile, todo, queues, meetings and
projects belong to the demo. Don't process the main `inbox/`, call real integrations
or send any messages.

The demo contains `inbox/Compare_proposals/` with two fictional offers and
requirements. Use `.claude/skills/task/SKILL.md` to move the bundle intact into
`context/projects/Compare_proposals/`, compare total first-year cost and requirement
coverage, and save the dated result and `README.md` there so `inbox/` ends up clean.
Explain that the inputs are synthetic. Don't copy demo profiles or indexes into the
live workspace and don't use `git checkout` as a reset. A rerun creates another fresh
workspace; removal is a separate owner action.
