---
name: setup-wizard
description: Configure a Yar workspace with dual-mode onboarding (Quick Start or 5-7 question interview), assistant persona and Plaud MCP, preserving all existing data.
---

Read the selected workspace `AGENTS.md`/`CLAUDE.md` and `.claude/skills/setup/SKILL.md`.
Follow that workflow in the owner's language.

Key rules:
- Initialization is create-if-missing (`python3 system/scripts/yar_workspace.py init`);
  never overwrite existing `context/todo/todo.md`, `context/me/profile.md`,
  `context/me/decisions.md`, `context/meetings/index.json` or `.yar/installed.md`.
- Keep root `AGENTS.md`/`CLAUDE.md` generic; store owner details in
  `context/me/profile.md` and `context/me/preferences.md`.
- If the owner did not already supply a task to execute immediately, explicitly
  offer **Quick Start (2 min)** vs **Guided Interview (5–7 questions, asked one
  at a time)**, including assistant persona (name, grammatical gender, tone) and
  Plaud MCP integration.
- Never run `git add`/`git commit` on owner data. Return saved files, status and
  clear next steps.
