---
name: plaud-sync
description: Connect official Plaud MCP or pull new meeting transcripts from Plaud into context/meetings/inbox/ with source_id deduplication.
---

# Sync meetings with Plaud MCP

Read the root contract (`AGENTS.md` / `CLAUDE.md`). Prefer the official **Plaud MCP**
(OAuth 2.0, zero email setup) over legacy email fetching.

## Step 1: Check whether Plaud MCP is connected

Look for Plaud MCP tools in the current session (`list_recordings` / `list_files`,
`get_recording` / `get_file`, `read_content` / `get_transcript`, `get_current_user`).

### If Plaud MCP is NOT connected

Guide the owner with the exact setup for their application:
- **ChatGPT / Codex Desktop & Claude Web / Desktop:** open **Connectors / Apps**,
  add **Plaud** (`https://mcp.plaud.ai/mcp`), and click **Authorize** in the browser.
- **Antigravity (`agy`):** run `agy mcp add plaud https://mcp.plaud.ai/mcp`, then
  type `/mcp` → select `plaud` → **Authenticate**.
- **Claude Code / Cursor / Windsurf / Zed:** run `npx -y @plaud-ai/mcp@latest install`
  in a terminal, authorize in browser, and restart the client.

For unattended 30-minute background polling without burning LLM tokens (e.g. on
an always-on Mac or Mac mini), point the owner to `system/scripts/plaud_sync/README.md`
(uses official `@plaud-ai/cli` with OAuth auto-refresh).

## Step 2: Sync new transcripts (when connected)

1. Read `context/meetings/index.json` (if present) to collect already-known
   `source_id` (Plaud `file_id`) values and filenames, plus list
   `context/meetings/inbox/` and `context/meetings/processed/`.
2. List recent Plaud recordings (`list_recordings` or `list_files`, newest first).
3. Skip recordings that are:
   - already tracked by `source_id` or matching filename/date+topic;
   - still transcribing (`processing_state` not completed / empty transcript) — leave
     them for the next sync rather than marking processed;
   - accidental ultra-short tests (< 30 seconds), unless the owner explicitly asked
     for them.
4. For each new completed recording, fetch all pages of its transcript (`read_content`
   or `get_transcript` following `next_cursor` until `complete: true`).
5. Save the full transcript to `context/meetings/inbox/YYYY-MM-DD_HH_MM_<sanitized_title>.txt`
   using the **actual recording start time** (`start_at` / `start_at_ms`) converted
   to the owner's local timezone, formatted as `MM:SS Speaker` lines.
6. If the owner asked to process meetings as well, run `meeting-processor` and
   record `"source_id": "<plaud_file_id>"` in `context/meetings/index.json`.

## Privacy reminder

When syncing sensitive client meetings (therapy, medical, legal), remind the owner
to verify participant consent and respect `context/me/boundaries.md`.
