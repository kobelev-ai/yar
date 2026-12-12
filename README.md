# Yar — a folder that helps you get work done

Drop materials into `inbox/`, ask your assistant for a result, and continue from
the saved work in `context/projects/` next time. Yar adds clear rules, a clean
3-folder structure and source-based memory to your own files. Models and apps can
change; your materials and results stay yours.

## Clean 3-folder workspace

```text
inbox/                  Single entry point: drop files, notes, transcripts or task folders
context/                All your data (backup = inbox/ + context/)
  projects/             Active projects & processed task folders (sources + results + README)
  meetings/             Transcript originals, summaries, index and speaker map
  todo/                 Single action list (todo.md), review queues and archive
  me/                   Profile, preferences (incl. assistant persona), decisions, boundaries
  people/               People cards
  goals/                Quarterly and weekly goals
  journal/              Notes and reflections
system/                 Distribution internals: helper scripts, templates, docs, tests
```

## Quick start

Clone the repository and open the folder in your AI assistant:

```bash
git clone https://github.com/kobelev-ai/yar.git my-assistant
cd my-assistant
```

### Option 1: Start with a real task right away

Drop a folder of materials into `inbox/`:

```text
inbox/
  Compare_proposals/
    Proposal A.pdf
    Proposal B.xlsx
    Requirements.txt
```

Tell the assistant: **“Read the Yar rules. Compare the proposals in
`inbox/Compare_proposals`: cost, scope and deadlines. Save a comparison and
recommendation, move the completed work into `context/projects/`, and list what
we still need to know.”**

The assistant moves the bundle intact into `context/projects/Compare_proposals/`
(keeping `inbox/` clean), saves a dated result alongside the preserved inputs,
and maintains a short `README.md` with status and where to continue.

### Option 2: Guided onboarding (`/setup`)

Ask `/setup` (or “set up Yar and let's get acquainted”). Yar offers two modes:
- **Quick Start (2 min):** your name, language, assistant name/tone → jump straight into your first task.
- **Guided Interview (5–7 questions, one at a time):** role, assistant persona,
  focus areas, key projects, key people, meeting recorder (Plaud MCP) and an
  optional brain dump into `context/todo/todo.md`.

Setup creates only missing files and never overwrites existing tasks, memory or
source materials. Optional Python 3.10+ helper:

```bash
python3 system/scripts/yar_workspace.py init
```

## Applications and prerequisites

- **Claude Code:** reads `CLAUDE.md`; workflows live in `.claude/skills/<name>/SKILL.md`.
- **Codex / ChatGPT Desktop:** reads `AGENTS.md`. Ask to set up Yar or solve a
  folder task in plain language.
- **Antigravity (`agy`) / other folder-enabled assistants:** open the folder and
  point the agent to `AGENTS.md`.

Before a live onboarding session, check: up-to-date OS/app, active assistant
subscription, and login to your meeting recorder (if using Plaud).

## Meeting transcripts with Plaud MCP (recommended)

Yar works natively with the official **Plaud MCP** (OAuth 2.0, zero email setup):

- **ChatGPT / Codex Desktop & Claude Web / Desktop:** add the **Plaud** connector (`https://mcp.plaud.ai/mcp`) in Connectors/Apps and authorize.
- **Antigravity (`agy`):** `agy mcp add plaud https://mcp.plaud.ai/mcp`, then run `/mcp` → `plaud` → Authenticate.
- **Claude Code / Cursor / Windsurf / Zed:** run `npx -y @plaud-ai/mcp@latest install` and restart your client.

Once connected, ask Yar: **“sync new meetings from Plaud”** (follows `.claude/skills/plaud-sync/SKILL.md`).
For optional 30-minute background polling without burning LLM tokens, see
[system/scripts/plaud_sync/](system/scripts/plaud_sync/README.md) (uses official `@plaud-ai/cli`).
For non-Plaud recorders that email transcripts, a legacy IMAP fallback lives in
[system/scripts/email_transcript_fetcher/](system/scripts/email_transcript_fetcher/README.md).

> **Privacy note:** If you record confidential client sessions (therapy, medical,
> legal), ensure participant consent and consider anonymizing sensitive details
> before sending transcripts to cloud services or models.

## Try an isolated demo

Ask `/demo` or run:

```bash
python3 system/scripts/yar_workspace.py demo
```

Creates a separate synthetic workspace under `demos/` with `inbox/Compare_proposals/`
and two fictional supplier offers. Your live `inbox/` and `context/` stay untouched.

## Workflows

| Request | What happens |
|---|---|
| “Set up Yar” / `/setup` | Choose Quick Start or 5–7 question guided interview; configure persona & Plaud |
| “Solve this folder task” / `/task <folder>` | Move `inbox/<name>/` → `context/projects/<name>/`, produce checked artifact & README |
| “Process inbox” / `/inbox` | Route loose files, transcripts and task bundles; preserve originals |
| “Sync Plaud meetings” / `/plaud-sync` | Pull new recordings via Plaud MCP (deduped by `source_id`) |
| “Process this meeting” | Index transcript, create summary, extract actions and confirmation candidates |
| “Give me a briefing” | Review verified tasks, dates, goals and waiting-for items |
| `/status`, `/brief <project>`, `/review` | Overview, project brief and confirmed review of open work |
| “Install this recipe” / `/pkg-installer <file>` | Authorized package installation recorded in `.yar/installed.md` |

## Data, backups and upgrades

All your live data lives strictly inside `inbox/` and `context/` (excluded from
Git by `.gitignore`). Git commits do **not** back up ignored files — back up
`inbox/` and `context/` separately.

Upgrading from Yar 2.3, 3.0 or 3.1? Run the verified migrator (SHA-256 backup +
conflict check + rollback):

```bash
python3 system/scripts/yar_workspace.py migrate
python3 system/scripts/yar_workspace.py migrate --apply
```

See [system/docs/upgrade/README.md](system/docs/upgrade/README.md).

## License

MIT
