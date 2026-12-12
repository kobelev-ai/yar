#!/usr/bin/env python3
"""
Official Plaud CLI transcript sync for Yar v4.0 (stdlib only, 0 LLM tokens).

Polls Plaud via `@plaud-ai/cli` (V2 JSON, OAuth auto-refresh) and saves newly
completed transcripts into `context/meetings/inbox/YYYY-MM-DD_HH_MM_<title>.txt`
using each recording's actual local start time.

Usage:
  python3 system/scripts/plaud_sync/sync_plaud.py --seed
  python3 system/scripts/plaud_sync/sync_plaud.py --once
  python3 system/scripts/plaud_sync/sync_plaud.py --file-id <f_...>
"""
from __future__ import annotations

import argparse
import json
import logging
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

log = logging.getLogger("yar-plaud-sync")


def resolve_workspace(explicit: str | None = None) -> Path:
    if explicit or os.environ.get("YAR_ROOT"):
        return Path(explicit or os.environ["YAR_ROOT"]).expanduser().resolve()
    here = Path(__file__).resolve()
    for candidate in (Path.cwd(), *Path.cwd().parents, *here.parents):
        if (candidate / ".yar-root").is_file():
            return candidate.resolve()
    raise ValueError("Could not locate Yar workspace (.yar-root). Pass --root or set YAR_ROOT.")


def meeting_paths(root: Path) -> tuple[Path, Path, Path]:
    meetings = root / "context" / "meetings"
    return meetings / "inbox", meetings / "processed", meetings / "index.json"


def plaud_env() -> dict[str, str]:
    env = os.environ.copy()
    env["PLAUD_LOCAL_V2_TOOLS_ENABLED"] = "1"
    env["PLAUD_TELEMETRY_DISABLED"] = "1"
    env["PLAUD_NO_UPDATE_NOTIFIER"] = "1"
    return env


def run_plaud_json(plaud_bin: str, args: list[str], timeout: int = 60) -> tuple[int, dict[str, Any] | None, str]:
    try:
        proc = subprocess.run(
            [plaud_bin, *args],
            env=plaud_env(),
            capture_output=True,
            text=True,
            timeout=timeout,
            stdin=subprocess.DEVNULL,
        )
    except subprocess.TimeoutExpired:
        return 124, None, f"plaud timed out after {timeout}s"
    except FileNotFoundError:
        return 127, None, f"plaud CLI not found ({plaud_bin}). Install via: npm install -g @plaud-ai/cli@latest"

    out = (proc.stdout or "").strip()
    err = (proc.stderr or "").strip()
    if proc.returncode != 0:
        return proc.returncode, None, f"{out}\n{err}".strip()

    idx = out.find("{")
    if idx == -1:
        return 1, None, f"No JSON in plaud output: {out[:300]}"
    try:
        return 0, json.loads(out[idx:]), err
    except json.JSONDecodeError as exc:
        return 1, None, f"Invalid JSON from plaud: {exc}"


def sanitize_filename(name: str) -> str:
    cleaned = re.sub(r'[/\\:*?"<>|]', " ", name)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned[:110].strip() or "Untitled"


def format_local_prefix(ms: int) -> str:
    dt = datetime.fromtimestamp(ms / 1000.0, tz=timezone.utc).astimezone()
    return dt.strftime("%Y-%m-%d_%H_%M")


def render_transcript(items: list[dict[str, Any]]) -> str:
    lines: list[str] = []
    for seg in items:
        text = str(seg.get("content") or "").strip()
        if not text:
            continue
        try:
            total_sec = max(0, int(float(seg.get("start_time") or 0) // 1000))
        except (TypeError, ValueError):
            total_sec = 0
        mins, secs = divmod(total_sec, 60)
        speaker = str(seg.get("speaker") or seg.get("original_speaker") or "Speaker 1").strip()
        lines.append(f"{mins:02d}:{secs:02d} {speaker}")
        lines.append(text)
    return "\n".join(lines) + ("\n" if lines else "")


def atomic_write(target: Path, text: str) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        mode="w",
        encoding="utf-8",
        dir=str(target.parent),
        prefix=f".{target.name}.",
        suffix=".tmp",
        delete=False,
    ) as tf:
        tf.write(text)
        tmp_path = Path(tf.name)
    tmp_path.replace(target)


def known_index_source_ids(index_path: Path) -> set[str]:
    if not index_path.is_file():
        return set()
    try:
        entries = json.loads(index_path.read_text(encoding="utf-8"))
        if isinstance(entries, list):
            return {str(e["source_id"]) for e in entries if isinstance(e, dict) and e.get("source_id")}
    except Exception:
        pass
    return set()


def load_state(state_path: Path) -> dict[str, Any]:
    default: dict[str, Any] = {"version": 1, "processed": {}, "pending_since": {}}
    if not state_path.is_file():
        return default
    try:
        data = json.loads(state_path.read_text(encoding="utf-8"))
        for k, v in default.items():
            data.setdefault(k, v)
        return data
    except Exception:
        return default


def save_state(state_path: Path, state: dict[str, Any]) -> None:
    atomic_write(state_path, json.dumps(state, ensure_ascii=False, indent=2) + "\n")


def fetch_transcript_items(plaud_bin: str, file_id: str, content_id: str) -> tuple[list[dict[str, Any]] | None, str | None]:
    items: list[dict[str, Any]] = []
    cursor: str | None = None
    for _ in range(100):
        args = ["recordings", "content", file_id, "--content-id", content_id, "--limit", "500", "--json"]
        if cursor:
            args += ["--cursor", cursor]
        rc, data, err = run_plaud_json(plaud_bin, args)
        if rc != 0 or not data:
            return None, err or f"rc={rc}"
        page_items = data.get("items")
        if isinstance(page_items, list):
            items.extend(page_items)
        elif isinstance(data.get("text"), str) and data["text"].strip():
            items.append({"start_time": 0, "speaker": "Speaker 1", "content": data["text"].strip()})
        if data.get("complete") or not data.get("next_cursor"):
            break
        cursor = str(data["next_cursor"])
    return items, None


def process_one(
    plaud_bin: str,
    file_id: str,
    inbox_dir: Path,
    processed_dir: Path,
    state: dict[str, Any],
    min_duration_ms: int,
    force: bool = False,
) -> str:
    rc, detail, err = run_plaud_json(plaud_bin, ["recordings", "get", file_id, "--json"])
    if rc != 0 or not detail:
        log.error("[%s] recordings get failed: %s", file_id, err)
        return "error"

    meta = detail.get("metadata") or {}
    raw_name = str(meta.get("name") or "Untitled").strip()
    duration_ms = int(meta.get("duration_ms") or 0)
    if not force and duration_ms < min_duration_ms:
        log.info("[%s] Skipping short recording (%dms): %s", file_id, duration_ms, raw_name)
        state["processed"][file_id] = {"status": "skipped_short", "name": raw_name}
        return "skipped"

    start_ms = int(meta.get("start_at_ms") or meta.get("created_at_ms") or int(time.time() * 1000))
    filename = f"{format_local_prefix(start_ms)}_{sanitize_filename(raw_name)}.txt"

    if not force and ((inbox_dir / filename).exists() or (processed_dir / filename).exists()):
        log.info("[%s] Already exists on disk: %s", file_id, filename)
        state["processed"][file_id] = {"status": "already_on_disk", "filename": filename}
        return "exists"

    transcript_obj = next((c for c in (detail.get("contents") or []) if c.get("content_type") == "TRANSCRIPT"), None)
    ready = (
        transcript_obj is not None
        and transcript_obj.get("availability") == "available"
        and transcript_obj.get("content_id")
        and transcript_obj.get("processing_state") not in ("pending", "processing", "queued", "running", "in_progress")
    )
    if not ready:
        now = int(time.time())
        first_seen = int(state["pending_since"].setdefault(file_id, now))
        if (now - first_seen) >= 48 * 3600:
            state["processed"][file_id] = {"status": "skipped_no_transcript", "name": raw_name}
            state["pending_since"].pop(file_id, None)
            return "skipped"
        log.info("[%s] Transcript still processing (%s); will retry next cycle", file_id, raw_name)
        return "pending"

    items, fetch_err = fetch_transcript_items(plaud_bin, file_id, str(transcript_obj["content_id"]))
    if fetch_err or items is None:
        log.error("[%s] Failed fetching transcript content: %s", file_id, fetch_err)
        return "error"

    rendered = render_transcript(items)
    if not rendered.strip():
        log.info("[%s] Empty transcript so far; will retry next cycle", file_id)
        return "pending"

    atomic_write(inbox_dir / filename, rendered)
    state["pending_since"].pop(file_id, None)
    state["processed"][file_id] = {
        "status": "saved",
        "filename": filename,
        "saved_at": datetime.now().astimezone().isoformat(timespec="seconds"),
    }
    log.info("[%s] Saved %s", file_id, filename)
    return "saved"


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="[%(asctime)s] %(levelname)s %(message)s")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", help="Explicit Yar workspace root (overrides YAR_ROOT)")
    parser.add_argument("--state-dir", help="Directory for local state.json (recommended outside iCloud)")
    parser.add_argument("--plaud-bin", default=os.environ.get("PLAUD_BIN") or shutil.which("plaud") or "plaud")
    parser.add_argument("--limit", type=int, default=30, help="Number of recent recordings to check (1-100)")
    parser.add_argument("--min-seconds", type=int, default=30, help="Skip recordings shorter than N seconds")
    parser.add_argument("--seed", action="store_true", help="Record current Plaud IDs without downloading")
    parser.add_argument("--once", action="store_true", help="Run a single poll pass")
    parser.add_argument("--file-id", help="Download a single Plaud recording ID")
    args = parser.parse_args()

    if not (args.seed or args.once or args.file_id):
        args.once = True

    root = resolve_workspace(args.root)
    inbox_dir, processed_dir, index_path = meeting_paths(root)
    state_dir = Path(args.state_dir or os.environ.get("PLAUD_SYNC_STATE_DIR") or (Path(__file__).resolve().parent)).expanduser().resolve()
    state_path = state_dir / "state.json"
    state = load_state(state_path)

    if args.seed:
        rc, data, err = run_plaud_json(args.plaud_bin, ["recordings", "list", "--limit", str(min(100, args.limit or 100)), "--json"])
        if rc != 0 or not data:
            log.error("Seed failed: %s", err)
            return 1
        added = 0
        for rec in data.get("recordings") or []:
            fid = rec.get("file_id")
            if fid and fid not in state["processed"]:
                state["processed"][fid] = {"status": "seeded", "name": rec.get("name")}
                added += 1
        save_state(state_path, state)
        log.info("Seeded %d recording(s) (total tracked: %d)", added, len(state["processed"]))
        return 0

    if args.file_id:
        res = process_one(args.plaud_bin, args.file_id, inbox_dir, processed_dir, state, args.min_seconds * 1000, force=True)
        save_state(state_path, state)
        return 0 if res in ("saved", "exists", "pending", "skipped") else 1

    rc, data, err = run_plaud_json(args.plaud_bin, ["recordings", "list", "--limit", str(min(100, args.limit)), "--json"])
    if rc != 0 or not data:
        log.error("Poll failed: %s", err)
        return 1

    known_ids = set(state["processed"].keys()) | known_index_source_ids(index_path)
    candidates = [r for r in (data.get("recordings") or []) if r.get("file_id") and r["file_id"] not in known_ids]
    if not candidates:
        log.info("No new recordings.")
        return 0

    candidates.reverse()
    for rec in candidates:
        process_one(args.plaud_bin, str(rec["file_id"]), inbox_dir, processed_dir, state, args.min_seconds * 1000)
        save_state(state_path, state)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
