# Background Plaud Sync (`@plaud-ai/cli`)

Optional unattended poller that pulls new completed transcripts from Plaud into
`context/meetings/inbox/` every 30 minutes using the official **`@plaud-ai/cli`**
(OAuth 2.0 with automatic token refresh, **0 LLM tokens** when idle).

> For interactive on-demand access inside your AI assistant, use the official
> **Plaud MCP** instead — see [.claude/skills/plaud-sync/SKILL.md](../../../.claude/skills/plaud-sync/SKILL.md).

## Prerequisites

- Node.js >= 20
- Python 3.10+ (standard library only)
- Plaud account

## Setup

1. Install and sign in to the official Plaud CLI:
   ```bash
   npm install -g @plaud-ai/cli@latest
   plaud login
   ```
2. Seed existing recording IDs so historical recordings aren't re-downloaded:
   ```bash
   python3 system/scripts/plaud_sync/sync_plaud.py --seed
   ```
3. Test one sync pass:
   ```bash
   python3 system/scripts/plaud_sync/sync_plaud.py --once
   ```
4. (macOS optional) Copy `com.yar.plaud-sync.plist.template` to
   `~/Library/LaunchAgents/com.yar.plaud-sync.plist`, replace `{{WORKSPACE_PATH}}`
   and `{{STATE_DIR}}`, then load it:
   ```bash
   launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/com.yar.plaud-sync.plist
   ```

## Two-machine / iCloud sync note

If you sync your workspace across two Macs (e.g. MacBook + Mac mini via iCloud):
- Keep `PLAUD_SYNC_STATE_DIR` **outside** iCloud so local state/locks never collide.
- Keep `plaud login` tokens on only one machine (or use Plaud MCP on your laptop
  and `@plaud-ai/cli` on your server) to avoid OAuth refresh-token conflicts.
- Let the background sync write only new files into `context/meetings/inbox/`;
  avoid concurrently editing shared files (`todo.md`, `index.json`) from two machines.
