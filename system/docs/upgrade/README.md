# Upgrade an existing Yar workspace to 4.0

User data is separate from the Git distribution. Ignored files aren't backed up
by Git. Make and verify a separate backup of your **whole workspace** (`inbox/`,
`context/`, and any legacy `ops/` or `tasks/` folders) before updating. Keep your
original copy until the upgraded workspace has been verified.

## Update distribution files

Check `git status` before fetching. Preserve local changes to instructions and
integrations. Fetch and merge distribution updates normally; resolve conflicting
customizations deliberately. Don't use `git reset`/`git checkout` to discard owner
files and don't stage user data into the public repository.

## Preview and migrate data paths

From the selected workspace root:

```bash
python3 system/scripts/yar_workspace.py migrate
python3 system/scripts/yar_workspace.py migrate --apply
```

The first command previews every move without modifying any file. Applying moves:

- `tasks/todo.md` (v2.3) → `context/todo/todo.md`
- `tasks/archive/*` (v2.3) → `context/todo/archive/*`
- `ops/tasks/*` (v3.0) → `context/todo/*`
- `ops/gtd/*` (v3.1) → `context/todo/*`
- `ops/meetings/*` (v3.0 / v3.1) → `context/meetings/*`
- `tasks/<work>/*` (v3.0 / v3.1 task folders, excluding `README.md`) → `context/projects/<work>/*`
- `context/me.md` (v2.3 / v3.0 / v3.1) → `context/me/profile.md`

*(In v2.3 workspaces, `context/meetings/` is already at its v4.0 location and is kept in place.)*

Before any move, all affected originals are copied to a verified local backup
under `.yar/backups/` with SHA-256 checksums in `manifest.json`. If any source
and destination conflict, or if multiple legacy todo lists exist, migration stops
before moving anything. Symlink sources and invalid JSON metadata are refused.
Operational paths inside `context/meetings/index.json`, `speaker_mappings.json`,
and `context/todo/review/queues.json` are updated while preserving custom queue
filenames. Initialization then creates only missing v4.0 files without resetting
existing contents.

## After migration

1. Open `context/todo/todo.md` and compare items/statuses against your backup.
2. Check `context/meetings/index.json`, `context/me/profile.md`, and migrated
   folders under `context/projects/`.
3. **Plaud integration:** switch from legacy IMAP fetching to official Plaud MCP
   (`.claude/skills/plaud-sync/SKILL.md`) or `@plaud-ai/cli` (`system/scripts/plaud_sync/`).
   If you keep the legacy email fetcher, update its `MEETINGS_PROCESSED` path to
   `context/meetings/processed/`.
4. Verify `git status` shows no owner data staged for publication.

## Restore if necessary

The migration manifest and verified originals live in the printed `.yar/backups/`
folder. On an ordinary failure, the helper automatically restores all moved files.
After an abrupt interruption, compare files against `manifest.json` and restore
only the needed originals into a recovery copy.
