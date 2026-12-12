# Legacy Email Transcript Fetcher (Fallback)

> **For Plaud users:** prefer the official **Plaud MCP** (`.claude/skills/plaud-sync/SKILL.md`)
> or official **`@plaud-ai/cli` sync** (`system/scripts/plaud_sync/`). They use OAuth 2.0,
> record exact meeting start timestamps, and don't depend on email forwarding.

Use this IMAP script only as a fallback for meeting recorders without an MCP server
that deliver `.txt` transcripts as email attachments (e.g. Otter or legacy AutoFlow rules).
