# Yar Version

**Distribution version:** 4.0
**Released:** 2026-12-12

## 4.0 — clean 3-folder root, dual-mode setup and Plaud MCP

- Clean 3-folder workspace root: `inbox/` (single entry point for files and task
  folders), `context/` (all owner data: `me/`, `projects/`, `people/`, `goals/`,
  `journal/`, `meetings/`, `todo/`), and `system/` (scripts, templates, docs, tests).
- Folder tasks drop into `inbox/<name>/` and move intact into `context/projects/<name>/`
  with dated results and a continuation `README.md`, keeping `inbox/` clean.
- Removed orphaned `ops/` and root `tasks/`; unified profile at `context/me/profile.md`
  and action tracking at `context/todo/todo.md`.
- Dual-mode `/setup`: offers Quick Start (2 min) or a conversational 5–7 question
  guided interview, preserving all v3.1 create-if-missing data safety rules, plus
  explicit assistant persona (name, grammatical gender, tone) in `context/me/preferences.md`.
- Official Plaud MCP workflow (`.claude/skills/plaud-sync/SKILL.md`, `source_id`
  deduplication in `context/meetings/index.json`) + optional background sync script
  using `@plaud-ai/cli` (`system/scripts/plaud_sync/`). Legacy IMAP fetcher moved to
  `system/scripts/email_transcript_fetcher/` as fallback.
- Verified `migrate` upgrades v2.3, v3.0 and v3.1 workspaces directly to v4.0 with
  SHA-256 backups, conflict detection and rollback.

## Older distributions

- **3.1 (2026-10-14):** separated `tasks/` work folders from `ops/gtd/`.
- **3.0 (2026-10-04):** folder tasks, confirmation queues, preserved originals.
- **2.3 (2026-05-13):** initial public release.

See [upgrade guide](../system/docs/upgrade/README.md) for preserving owner data
and migrating older paths. Instance-specific history and package records are local
files created during setup or migration.
