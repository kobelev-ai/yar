---
name: setup
description: Configure Yar with Quick Start or a 5-7 question guided onboarding interview, assistant persona and Plaud MCP while preserving existing files. Use for new setup or explicit reconfiguration.
---

# Set up Yar

Read the root contract (`AGENTS.md` / `CLAUDE.md`). Match the owner's language.

## Safety rules (always apply)

1. Run `python3 system/scripts/yar_workspace.py init` from the selected workspace
   (or create only missing files from `system/templates/` if Python is unavailable).
2. If `init` reports legacy paths (`ops/tasks/`, `ops/gtd/`, `ops/meetings/`,
   `tasks/`, `context/me.md`), stop and offer `python3 system/scripts/yar_workspace.py migrate`
   before creating a second task list.
3. Never overwrite an existing `context/todo/todo.md`, `context/me/profile.md`,
   `context/me/decisions.md`, `context/meetings/index.json`, `speaker_mappings.json`
   or `.yar/installed.md`. On reconfiguration, update only explicitly requested
   profile/preference fields and preserve originals first.
4. Keep root `AGENTS.md`/`CLAUDE.md` generic — owner details live strictly in
   `context/me/profile.md` and `context/me/preferences.md`.
5. Never run `git add` or `git commit` on owner data. Don't replace the owner's
   chosen model or application.

## Choose onboarding mode

- **If the owner already gave a concrete task or materials in `inbox/`:** run
  **Quick Start** — ask only missing name/language (and optional assistant name/tone),
  initialize missing workspace files, and immediately run `.claude/skills/task/SKILL.md`
  to deliver the first result in `context/projects/<name>/`.
- **If the owner asked to set up Yar / get acquainted (`/setup`):** explicitly
  offer two options:
  1. **Quick Start (2 min):** name, language, assistant persona → jump straight
     into the first real task from `inbox/`.
  2. **Guided Interview (5–7 min, conversational, ONE question at a time):**
     ask each question sequentially (never dump all 7 at once); accept short
     answers and use sensible defaults:
     1. **Name & Role:** How should I address you, and what do you do (role/practice/company)?
     2. **Assistant Persona:** Keep **Yar** (default: in Russian — masculine gender,
        direct peer tone «ты»; in English — direct colleague tone) or choose
        another name, grammatical gender and tone? Record explicitly in
        `context/me/preferences.md`.
     3. **Focus Areas & Goals:** What are your 2–3 main focus areas and key goals
        for this quarter? → `context/me/profile.md` and `context/goals/quarterly.md`.
     4. **Active Projects:** What are your 2–5 key projects right now? → Create
        `context/projects/<Project>/README.md` from `system/templates/project.md.template`.
     5. **Key People:** Who do you work with most often (names & roles)? → Create
        `context/people/<Person>.md` from `system/templates/person.md.template`.
     6. **Meeting Recorder & Plaud MCP:** Do you record meetings (Plaud, Otter,
        etc.)? If Plaud → offer 2-minute setup via `.claude/skills/plaud-sync/SKILL.md`
        (official Plaud MCP, OAuth — no email fetcher needed). If sensitive client
        sessions (therapy, medical, legal) are mentioned, note consent/anonymization.
     7. **Quick Brain Dump (optional):** Want to dump 3–5 current tasks, promises
        or things you're waiting on into `context/todo/todo.md`? (Skip if they prefer.)

## Wrap up

Show the files created/updated and summarize the 3-folder mental model:
- `inbox/` — drop any file, note, transcript or task folder here.
- `context/` — where your projects, meetings, todo list and memory live.
- `system/` — internal scripts and templates (you rarely need to open it).

Use `setup-wizard` only if the host supports subagents; otherwise follow this
workflow directly in the main assistant.
