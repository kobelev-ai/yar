#!/usr/bin/env python3
"""Local Yar workspace operations (v4.0). Python 3.10+, standard library only."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
from datetime import datetime
from uuid import uuid4

VERSION = "4.0"
DISTRIBUTION = Path(__file__).resolve().parent.parent.parent
TEMPLATES_DIR = DISTRIBUTION / "system" / "templates"
QUEUES = {
    "closures": "context/todo/review/closures.md",
    "insights": "context/todo/review/insights.md",
}


def workspace_root(explicit: str | None = None) -> Path:
    if explicit or os.environ.get("YAR_ROOT"):
        return Path(explicit or os.environ["YAR_ROOT"]).expanduser().resolve()
    for path in (Path.cwd(), *Path.cwd().parents):
        if (path / ".yar-root").is_file():
            return path.resolve()
    return DISTRIBUTION


def local_path(root: Path, relative: str) -> Path:
    name = Path(relative)
    if name.is_absolute() or ".." in name.parts:
        raise ValueError(f"Expected a path within the workspace: {relative}")
    path = root / name
    if not path.resolve().is_relative_to(root.resolve()):
        raise ValueError(f"Path leaves the workspace: {relative}")
    for parent in (path, *path.parents):
        if parent == root:
            break
        if parent.is_symlink():
            raise ValueError(f"Symlink path needs manual review: {relative}")
    return path


def create_once(root: Path, relative: str, content: str) -> bool:
    path = local_path(root, relative)
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with path.open("x", encoding="utf-8") as output:
            output.write(content)
    except FileExistsError:
        if not path.is_file():
            raise ValueError(f"Expected a regular file: {relative}")
        return False
    return True


def render_template(name: str, values: dict[str, str]) -> str:
    text = (TEMPLATES_DIR / name).read_text(encoding="utf-8")
    for key, value in values.items():
        text = text.replace("{{" + key + "}}", value)
    return text


def _has_real_files(folder: Path, ignore_names: set[str] | None = None) -> bool:
    ignore = ignore_names or {".gitkeep"}
    if folder.is_symlink() or folder.is_file():
        return True
    if not folder.exists():
        return False
    for p in folder.rglob("*"):
        if p.is_symlink():
            return True
        if p.is_file() and p.name not in ignore:
            return True
    return False


def _has_legacy_tasks(root: Path) -> bool:
    tasks_dir = root / "tasks"
    if tasks_dir.is_symlink() or tasks_dir.is_file():
        return True
    if not tasks_dir.exists():
        return False
    for p in tasks_dir.rglob("*"):
        if p.is_symlink():
            return True
        if p.is_file():
            rel = p.relative_to(tasks_dir)
            if rel.name == ".gitkeep" or rel == Path("README.md"):
                continue
            return True
    return False


def _detect_legacy_data(root: Path) -> bool:
    if (root / "context/me.md").exists() or (root / "context/me.md").is_symlink():
        return True
    if _has_legacy_tasks(root):
        return True
    for legacy_dir in ("ops/tasks", "ops/gtd", "ops/meetings"):
        if _has_real_files(root / legacy_dir):
            return True
    return False


def initialize(
    root: Path,
    name: str = "",
    language: str = "",
    assistant_name: str = "Yar",
    assistant_gender: str = "masculine",
) -> list[str]:
    root.mkdir(parents=True, exist_ok=True)
    if _detect_legacy_data(root):
        raise ValueError("Legacy workspace files found (v2.3/3.0/3.1). Preview migrate before init.")

    queues_path = local_path(root, "context/todo/review/queues.json")
    queues = json.loads(queues_path.read_text(encoding="utf-8")) if queues_path.exists() else QUEUES
    if not isinstance(queues, dict) or any(not isinstance(queues.get(k), str) for k in QUEUES):
        raise ValueError("Review queues must declare local closures and insights paths.")

    values = {
        "OWNER_NAME": name or "(add when useful)",
        "OWNER_ROLE": "(add when useful)",
        "OWNER_COMPANY": "(add when useful)",
        "FOCUS_AREAS_LIST": "- Start with one real task",
        "KEY_PEOPLE_LIST": "- (add when useful)",
    }
    prefs_content = (
        "# Preferences\n\n"
        "## Communication\n"
        f"- Language: {language or 'match the owner conversation'}\n"
        "- Briefing: on request\n\n"
        "## Assistant Persona\n"
        f"- Name: {assistant_name or 'Yar'}\n"
        f"- Grammatical gender: {assistant_gender or 'masculine'}\n"
        "- Tone: direct, peer colleague, concise\n"
    )
    contents = {
        ".yar-root": "Yar workspace marker.\n",
        "context/todo/todo.md": (TEMPLATES_DIR / "todo.md.template").read_text(encoding="utf-8"),
        "context/todo/review/queues.json": json.dumps(QUEUES, indent=2) + "\n",
        queues["closures"]: "# Possible closures\n\nCandidates only; explicit owner confirmation is required.\n",
        queues["insights"]: "# Memory and decision candidates\n\nCandidates only; explicit owner confirmation is required.\n",
        "context/meetings/index.json": "[]\n",
        "context/meetings/speaker_mappings.json": "{}\n",
        "context/me/profile.md": render_template("profile.md.template", values),
        "context/me/preferences.md": prefs_content,
        "context/me/decisions.md": "# Confirmed decisions\n\nAppend-only. Record explicit confirmations and their sources.\n",
        "context/me/ideas.md": "# Ideas\n\nProposals and ideas; not commitments.\n",
        "context/me/speaker_signals.md": "# Speaker identification signals\n\nUse confirmed signals; keep uncertainty explicit.\n",
        "context/me/boundaries.md": "# Owner-defined processing boundaries\n\nNo rules recorded yet.\n",
        ".yar/installed.md": (TEMPLATES_DIR / "installed.md.template").read_text(encoding="utf-8"),
        ".yar/workspace.json": json.dumps({"version": VERSION, "created": datetime.now().astimezone().isoformat()}, indent=2) + "\n",
    }

    # Preflight all destinations before creating any files.
    for relative in contents:
        path = local_path(root, relative)
        if path.exists() and not path.is_file():
            raise ValueError(f"Expected a regular file: {relative}")
        for parent in path.parents:
            if parent == root:
                break
            if parent.exists() and not parent.is_dir():
                raise ValueError(f"Destination directory blocked: {relative}")

    created = [path for path, text in contents.items() if create_once(root, path, text)]
    for relative in [
        "inbox/processed",
        "context/projects/archive",
        "context/people",
        "context/goals/archive/weekly",
        "context/journal",
        "context/meetings/inbox",
        "context/meetings/processed",
        "context/meetings/docs",
        "context/todo/archive",
    ]:
        local_path(root, relative).mkdir(parents=True, exist_ok=True)
    return created


def create_task(root: Path, name: str, goal: str = "", in_inbox: bool = False) -> Path:
    relative = Path(name)
    if not name.strip() or relative.is_absolute() or any(part in {".", ".."} for part in name.split("/")):
        raise ValueError("Give a nonempty project/task name without absolute or parent paths.")
    base_dir = Path("inbox") if in_inbox else Path("context/projects")
    folder = local_path(root, str(base_dir / relative))
    if folder.exists() and not folder.is_dir():
        raise ValueError("The project/task name is already a file.")
    folder.mkdir(parents=True, exist_ok=True)
    create_once(root, str(folder.relative_to(root) / "README.md"), render_template("task.md.template", {
        "TASK_NAME": relative.name,
        "GOAL": goal or "Use the owner's requested result; ask if it is unknown.",
        "TODAY": datetime.now().astimezone().isoformat(timespec="minutes"),
    }))
    return folder


def create_demo(root: Path) -> Path:
    folder = local_path(root, "demos/" + datetime.now().strftime("%y-%m-%d_%H%M%S_") + uuid4().hex[:8])
    folder.mkdir(parents=True, exist_ok=False)
    # Distribution code and workflows are copied, never real working data.
    for filename in ["AGENTS.md", "CLAUDE.md", "README.md", ".gitignore"]:
        shutil.copy2(DISTRIBUTION / filename, folder / filename)
    for dirname in [".claude", "system/templates"]:
        shutil.copytree(
            DISTRIBUTION / dirname,
            folder / dirname,
            ignore=shutil.ignore_patterns(".env*", "*.log", "__pycache__", "settings.local.json"),
        )
    (folder / "system/scripts").mkdir(parents=True, exist_ok=True)
    shutil.copy2(DISTRIBUTION / "system/scripts/yar_workspace.py", folder / "system/scripts/yar_workspace.py")
    initialize(folder, "Fictional demo owner", "English")
    # Stage the demo bundle in inbox/ so the owner experiences the inbox -> context/projects/ flow.
    demo_bundle = create_task(
        folder,
        "Compare_proposals",
        "Compare total first-year cost, coverage and delivery; recommend with source references and move completed work to context/projects/Compare_proposals/.",
        in_inbox=True,
    )
    for source in (TEMPLATES_DIR / "demo/offers").iterdir():
        if source.is_file():
            shutil.copy2(source, demo_bundle / source.name)
    return folder


def digest(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest() if hasattr(hashlib, "file_digest") else hashlib.sha256(stream.read()).hexdigest()


def migration_plan(root: Path) -> list[tuple[str, str]]:
    plan: list[tuple[str, str]] = []

    # 1. Legacy single-file profile: context/me.md -> context/me/profile.md
    old_profile = root / "context/me.md"
    if old_profile.is_symlink():
        raise ValueError("Symlink legacy file needs manual review: context/me.md")
    if old_profile.exists():
        plan.append(("context/me.md", "context/me/profile.md"))

    # 2. Legacy v2.3 todo: tasks/todo.md -> context/todo/todo.md
    old_todo = root / "tasks/todo.md"
    if old_todo.is_symlink():
        raise ValueError("Symlink legacy file needs manual review: tasks/todo.md")
    if old_todo.exists():
        plan.append(("tasks/todo.md", "context/todo/todo.md"))

    # 3. Legacy directory mappings (v2.3 / v3.0 / v3.1 -> v4.0)
    dir_mappings = [
        ("tasks/archive", "context/todo/archive"),
        ("ops/tasks", "context/todo"),
        ("ops/gtd", "context/todo"),
        ("ops/meetings", "context/meetings"),
    ]
    for old, new in dir_mappings:
        source = root / old
        if source.is_symlink():
            raise ValueError(f"Symlink legacy folder needs manual review: {old}")
        if source.exists() and not source.is_dir():
            raise ValueError(f"Expected a legacy directory: {old}")
        if source.exists():
            for item in sorted(source.rglob("*")):
                local_path(root, str(item.relative_to(root)))
                if item.is_file() and item.name != ".gitkeep":
                    plan.append((str(item.relative_to(root)), str(Path(new) / item.relative_to(source))))

    # 4. Legacy v3.0/v3.1 task work folders under tasks/ -> context/projects/
    tasks_root = root / "tasks"
    if tasks_root.is_symlink():
        raise ValueError("Symlink legacy folder needs manual review: tasks")
    if tasks_root.exists() and not tasks_root.is_dir():
        raise ValueError("Expected a legacy directory: tasks")
    if tasks_root.exists():
        for item in sorted(tasks_root.rglob("*")):
            rel_in_tasks = item.relative_to(tasks_root)
            top = rel_in_tasks.parts[0]
            if top in {"todo.md", "archive", "README.md", ".gitkeep"}:
                continue
            local_path(root, str(item.relative_to(root)))
            if item.is_file() and item.name != ".gitkeep":
                plan.append((str(item.relative_to(root)), str(Path("context/projects") / rel_in_tasks)))

    # Validate destinations & detect conflicts before any move.
    destinations: set[str] = set()
    for old, new in plan:
        if new in destinations:
            raise ValueError(f"Multiple legacy files target {new}. Neither was changed.")
        destinations.add(new)
        source, dest = local_path(root, old), local_path(root, new)
        if not source.is_file():
            raise ValueError(f"Expected a regular source: {old}")
        if dest.exists():
            raise ValueError(f"Migration conflict: {old} and {new} both exist. Neither was changed.")
        for parent in dest.parents:
            if parent == root:
                break
            if parent.exists() and not parent.is_dir():
                raise ValueError(f"Migration destination blocked: {new}")
    return plan


def rewrite_operational_paths(value, root: Path):
    if isinstance(value, dict):
        return {k: rewrite_operational_paths(v, root) for k, v in value.items()}
    if isinstance(value, list):
        return [rewrite_operational_paths(v, root) for v in value]
    if isinstance(value, str):
        for old, new in [
            ("ops/meetings/", "context/meetings/"),
            (str(root / "ops/meetings") + "/", str(root / "context/meetings") + "/"),
            ("ops/tasks/", "context/todo/"),
            (str(root / "ops/tasks") + "/", str(root / "context/todo") + "/"),
            ("ops/gtd/", "context/todo/"),
            (str(root / "ops/gtd") + "/", str(root / "context/todo") + "/"),
        ]:
            if value.startswith(old):
                return new + value[len(old):]
    return value


def migrate(root: Path, apply: bool = False) -> dict:
    plan = migration_plan(root)
    # Validate JSON metadata before any move.
    metadata: dict[str, str] = {}
    json_targets = {
        "context/meetings/index.json",
        "context/meetings/speaker_mappings.json",
        "context/todo/review/queues.json",
    }
    for old, new in plan:
        if new in json_targets:
            original = json.loads((root / old).read_text(encoding="utf-8"))
            updated = rewrite_operational_paths(original, root)
            if updated != original:
                metadata[new] = json.dumps(updated, ensure_ascii=False, indent=2) + "\n"
    # Also validate existing context/meetings JSON (v2.3 already stored meetings under context/meetings)
    for existing_json in ("context/meetings/index.json", "context/meetings/speaker_mappings.json"):
        p = root / existing_json
        if p.is_file() and existing_json not in {n for _, n in plan}:
            json.loads(p.read_text(encoding="utf-8"))

    result: dict = {"moves": [{"from": a, "to": b} for a, b in plan], "applied": False}
    if not apply:
        return result
    if not plan:
        result["created"] = initialize(root)
        result["applied"] = True
        return result

    backup = local_path(root, ".yar/backups/" + datetime.now().strftime("%y-%m-%d_%H%M%S_") + uuid4().hex[:8] + "_v4")
    manifest = []
    for old, new in plan:
        saved = backup / "originals" / old
        saved.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(root / old, saved)
        checksum = digest(root / old)
        if digest(saved) != checksum:
            raise OSError(f"Backup verification failed: {old}")
        manifest.append({"from": old, "to": new, "sha256": checksum})
    (backup / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    moved, owned_destinations = [], []
    try:
        for record in manifest:
            source, dest = root / record["from"], root / record["to"]
            dest.parent.mkdir(parents=True, exist_ok=True)
            # Exclusive creation prevents an existing destination being overwritten.
            with dest.open("xb") as output:
                owned_destinations.append(dest)
                with source.open("rb") as input_file:
                    shutil.copyfileobj(input_file, output)
            if digest(dest) != record["sha256"]:
                raise OSError(f"Move verification failed: {record['from']}")
            source.unlink()
            moved.append(record)
        for relative, content in metadata.items():
            (root / relative).write_text(content, encoding="utf-8")
        result["created"] = initialize(root)
    except Exception:
        for record in reversed(moved):
            source = root / record["from"]
            if not source.exists():
                source.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(backup / "originals" / record["from"], source)
        for dest in owned_destinations:
            dest.unlink(missing_ok=True)
        raise

    result.update({"applied": True, "backup": str(backup)})
    # Remove only empty legacy directories; preserve unexpected files or markers.
    for relative in ["tasks/archive", "tasks", "ops/tasks", "ops/gtd", "ops/meetings", "ops"]:
        folder = root / relative
        if not folder.exists() or folder.is_symlink():
            continue
        for path in sorted(folder.rglob("*"), key=lambda p: len(p.parts), reverse=True):
            if path.is_dir() and not path.is_symlink():
                try:
                    path.rmdir()
                except OSError:
                    pass
        try:
            folder.rmdir()
        except OSError:
            pass
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", help="explicit workspace; overrides YAR_ROOT")
    commands = parser.add_subparsers(dest="command", required=True)

    setup = commands.add_parser("init", help="create missing files, preserving existing contents")
    setup.add_argument("--name", default="")
    setup.add_argument("--language", default="")
    setup.add_argument("--assistant-name", default="Yar")
    setup.add_argument("--assistant-gender", default="masculine")

    task = commands.add_parser("task", help="create a project/task folder and missing README")
    task.add_argument("name")
    task.add_argument("--goal", default="")
    task.add_argument("--in-inbox", action="store_true", help="stage folder under inbox/ instead of context/projects/")

    commands.add_parser("demo", help="create a separate synthetic workspace")

    upgrade = commands.add_parser("migrate", help="preview legacy moves; --apply makes a verified backup and migrates to v4.0")
    upgrade.add_argument("--apply", action="store_true")

    args = parser.parse_args()
    root = workspace_root(args.root)
    try:
        if args.command == "init":
            result = {
                "root": str(root),
                "created": initialize(
                    root,
                    args.name,
                    args.language,
                    args.assistant_name,
                    args.assistant_gender,
                ),
            }
        elif args.command == "task":
            result = {"task": str(create_task(root, args.name, args.goal, in_inbox=args.in_inbox))}
        elif args.command == "demo":
            result = {"demo": str(create_demo(root)), "synthetic": True}
        else:
            result = migrate(root, args.apply)
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except (OSError, ValueError) as error:
        print(f"Yar: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
