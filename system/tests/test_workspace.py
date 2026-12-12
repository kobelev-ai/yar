"""Data-preservation and structure tests for Yar v4.0 filesystem operations."""
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

REPO = Path(__file__).resolve().parent.parent.parent
spec = importlib.util.spec_from_file_location("yar_workspace", REPO / "system/scripts/yar_workspace.py")
yar = importlib.util.module_from_spec(spec)
spec.loader.exec_module(yar)


class WorkspaceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()

    def write(self, relative, data):
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data if isinstance(data, bytes) else data.encode())
        return path

    def test_clean_three_folder_root(self):
        tracked = subprocess.run(
            ["git", "ls-files"],
            cwd=REPO,
            text=True,
            capture_output=True,
            check=True,
        ).stdout.splitlines()
        visible_dirs = sorted({
            p.split("/", 1)[0]
            for p in tracked
            if "/" in p and not p.startswith(".")
        })
        self.assertEqual(visible_dirs, ["context", "inbox", "system"])

    def test_reinitialization_preserves_all_existing_data(self):
        yar.initialize(self.root, "Existing owner", "Russian", "Yar", "masculine")
        prefs = (self.root / "context/me/preferences.md").read_text()
        self.assertIn("Name: Yar", prefs)
        self.assertIn("Grammatical gender: masculine", prefs)
        for path in [
            "context/todo/todo.md",
            "context/me/profile.md",
            "context/meetings/index.json",
            "context/me/decisions.md",
        ]:
            self.write(path, "Owner's actual content\n")
        before = {p.relative_to(self.root): p.read_bytes() for p in self.root.rglob("*") if p.is_file()}
        self.assertEqual(yar.initialize(self.root, "Another name"), [])
        for path, content in before.items():
            self.assertEqual((self.root / path).read_bytes(), content)

    def test_existing_queue_paths_are_respected(self):
        self.write(
            "context/todo/review/queues.json",
            json.dumps({
                "closures": "context/todo/review/custom.md",
                "insights": "context/todo/review/custom_ideas.md",
            }),
        )
        yar.initialize(self.root)
        self.assertTrue((self.root / "context/todo/review/custom.md").is_file())
        self.assertFalse((self.root / "context/todo/review/closures.md").exists())

    def test_legacy_init_requires_migration_for_2_3_3_0_and_3_1(self):
        for legacy_path in [
            "tasks/todo.md",
            "ops/tasks/review/custom.md",
            "ops/gtd/todo.md",
            "ops/meetings/index.json",
            "tasks/Client/README.md",
            "context/me.md",
        ]:
            with tempfile.TemporaryDirectory() as tmp:
                r = Path(tmp).resolve()
                p = r / legacy_path
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text("Actual owner content\n")
                with self.assertRaises(ValueError):
                    yar.initialize(r)
                self.assertTrue(p.exists())
                self.assertFalse((r / "context/todo/todo.md").exists())

    def test_nested_project_reuses_current_pointer_and_keeps_inputs(self):
        folder = yar.create_task(self.root, "Customer/Compare", "Compare these proposals")
        self.assertEqual(folder, self.root / "context/projects/Customer/Compare")
        original = self.write("context/projects/Customer/Compare/materials/Proposal.pdf", b"original input")
        readme = folder / "README.md"
        readme.write_text("Current result: result.md; resume from here.")
        yar.create_task(self.root, "Customer/Compare", "Changed goal")
        self.assertEqual(original.read_bytes(), b"original input")
        self.assertEqual(readme.read_text(), "Current result: result.md; resume from here.")

    def test_task_staging_in_inbox(self):
        staged = yar.create_task(self.root, "Draft_offer", "Compare offers", in_inbox=True)
        self.assertEqual(staged, self.root / "inbox/Draft_offer")
        self.assertTrue((staged / "README.md").is_file())

    def test_task_rejects_parent_paths_and_symlink_escape(self):
        for name in ["../escape", "/outside", ".", "a/../b", ""]:
            with self.assertRaises(ValueError):
                yar.create_task(self.root, name)
        (self.root / "context/projects").mkdir(parents=True)
        (self.root / "context/projects/linked").symlink_to(self.root.parent, target_is_directory=True)
        with self.assertRaises(ValueError):
            yar.create_task(self.root, "linked/escape")

    def test_demo_is_separate_stages_in_inbox_and_never_resets_main(self):
        yar.initialize(self.root)
        live = self.write("context/todo/todo.md", "- [ ] Real confidential commitment\n")
        first = yar.create_demo(self.root)
        second = yar.create_demo(self.root)
        self.assertNotEqual(first, second)
        self.assertEqual(live.read_text(), "- [ ] Real confidential commitment\n")
        self.assertTrue((first / ".yar-root").exists())
        inputs = first / "inbox/Compare_proposals"
        self.assertEqual(len(list(inputs.glob("offer_*.md"))), 2)
        self.assertIn("fictional", (first / "context/me/profile.md").read_text().lower())
        subprocess.run(
            ["python3", str(first / "system/scripts/yar_workspace.py"), "--root", str(first), "init"],
            check=True,
            capture_output=True,
        )

    def test_root_is_found_from_inside_project_and_explicit_wins(self):
        yar.initialize(self.root)
        nested = yar.create_task(self.root, "Nested/Work")
        before = Path.cwd()
        try:
            os.chdir(nested)
            with patch.dict(os.environ, {}, clear=True):
                self.assertEqual(yar.workspace_root(), self.root)
                self.assertEqual(yar.workspace_root(str(self.root / "other")), self.root / "other")
        finally:
            os.chdir(before)

    def legacy_v2_3_files(self):
        self.write("tasks/todo.md", b"- [ ] Keep this\n- [x] Already done\n")
        self.write("tasks/archive/2026-W20.md", b"- [x] Original archived action\n")
        self.write("context/me.md", b"# Owner profile\n")
        self.write("context/meetings/processed/Meeting original.txt", b"Speaker 1: original wording\n")
        self.write("context/meetings/index.json", json.dumps([{"file": "context/meetings/processed/Meeting original.txt"}]))
        self.write("context/meetings/speaker_mappings.json", "{}")

    def test_v2_3_migration_preview_and_apply(self):
        self.legacy_v2_3_files()
        before = {p.relative_to(self.root): p.read_bytes() for p in self.root.rglob("*") if p.is_file()}
        preview = yar.migrate(self.root)
        self.assertFalse(preview["applied"])
        self.assertEqual(len(preview["moves"]), 3)
        self.assertEqual(before, {p.relative_to(self.root): p.read_bytes() for p in self.root.rglob("*") if p.is_file()})

        original_todo = (self.root / "tasks/todo.md").read_bytes()
        result = yar.migrate(self.root, apply=True)
        self.assertEqual((self.root / "context/todo/todo.md").read_bytes(), original_todo)
        self.assertEqual((self.root / "context/me/profile.md").read_bytes(), b"# Owner profile\n")
        self.assertFalse((self.root / "tasks/todo.md").exists())
        self.assertFalse((self.root / "context/me.md").exists())
        # Meetings in v2.3 were already under context/meetings/ and stay intact.
        self.assertTrue((self.root / "context/meetings/processed/Meeting original.txt").is_file())
        backup = Path(result["backup"])
        for row in json.loads((backup / "manifest.json").read_text()):
            self.assertEqual(yar.digest(backup / "originals" / row["from"]), row["sha256"])
        self.assertEqual(yar.migrate(self.root, apply=True)["moves"], [])
        self.assertEqual(yar.initialize(self.root), [])

    def test_v3_1_migration_preserves_custom_queues_meetings_and_task_folders(self):
        todo = b"- [ ] Real promise\n- [X] Completed item\n"
        self.write("ops/gtd/todo.md", todo)
        queues = {
            "closures": "ops/gtd/review/custom.md",
            "insights": "ops/gtd/review/custom_ideas.md",
            "focus_history": "ops/gtd/archive/focus.md",
        }
        self.write("ops/gtd/review/queues.json", json.dumps(queues))
        self.write(queues["closures"], "Owner's closure candidates\n")
        self.write(queues["insights"], "Owner's memory candidates\n")
        self.write(queues["focus_history"], "Dated old focus\n")
        self.write("ops/meetings/processed/Call.txt", b"Speaker 1: hello\n")
        self.write("ops/meetings/index.json", json.dumps([{"file": "ops/meetings/processed/Call.txt"}]))
        self.write("ops/meetings/speaker_mappings.json", "{}")
        self.write("tasks/Client/README.md", "Current result: report.md\n")
        self.write("tasks/Client/materials/Offer.bin", b"\x00\xffOriginal")
        self.write("context/me.md", "# Owner\n")

        before = {p.relative_to(self.root): p.read_bytes() for p in self.root.rglob("*") if p.is_file()}
        result = yar.migrate(self.root, apply=True)

        self.assertEqual((self.root / "context/todo/todo.md").read_bytes(), todo)
        self.assertEqual((self.root / "context/me/profile.md").read_bytes(), b"# Owner\n")
        self.assertEqual((self.root / "context/projects/Client/materials/Offer.bin").read_bytes(), b"\x00\xffOriginal")
        self.assertFalse((self.root / "ops").exists())
        self.assertFalse((self.root / "tasks").exists())

        updated_queues = json.loads((self.root / "context/todo/review/queues.json").read_text())
        for key, old_path in queues.items():
            self.assertEqual(updated_queues[key], old_path.replace("ops/gtd/", "context/todo/"))
            self.assertEqual((self.root / updated_queues[key]).read_bytes(), before[Path(old_path)])
        self.assertFalse((self.root / "context/todo/review/closures.md").exists())

        updated_index = json.loads((self.root / "context/meetings/index.json").read_text())
        self.assertEqual(updated_index[0]["file"], "context/meetings/processed/Call.txt")
        self.assertTrue((self.root / updated_index[0]["file"]).is_file())

        backup = Path(result["backup"])
        for row in json.loads((backup / "manifest.json").read_text()):
            self.assertEqual(yar.digest(backup / "originals" / row["from"]), row["sha256"])
        self.assertEqual(yar.migrate(self.root, apply=True)["moves"], [])
        self.assertEqual(yar.initialize(self.root), [])

    def test_v3_0_migration_rewrites_ops_tasks_to_context_todo(self):
        self.write("ops/tasks/todo.md", "- [ ] v3.0 promise\n")
        self.write("ops/tasks/review/queues.json", json.dumps({"closures": "ops/tasks/review/c.md", "insights": "ops/tasks/review/i.md"}))
        self.write("ops/tasks/review/c.md", "closure\n")
        self.write("ops/tasks/review/i.md", "insight\n")
        self.write("tasks/Report/draft.md", "Draft\n")
        yar.migrate(self.root, apply=True)
        self.assertEqual((self.root / "context/todo/todo.md").read_text(), "- [ ] v3.0 promise\n")
        self.assertEqual((self.root / "context/projects/Report/draft.md").read_text(), "Draft\n")
        queues = json.loads((self.root / "context/todo/review/queues.json").read_text())
        self.assertEqual(queues["closures"], "context/todo/review/c.md")
        self.assertFalse((self.root / "ops").exists())

    def test_migration_conflict_stops_before_any_move(self):
        self.write("ops/gtd/todo.md", "Old list\n")
        self.write("context/todo/todo.md", "New list\n")
        with self.assertRaises(ValueError):
            yar.migrate(self.root, apply=True)
        self.assertEqual((self.root / "ops/gtd/todo.md").read_text(), "Old list\n")
        self.assertEqual((self.root / "context/todo/todo.md").read_text(), "New list\n")
        self.assertFalse((self.root / ".yar/backups").exists())

    def test_multiple_legacy_lists_conflict_before_any_move(self):
        self.write("ops/tasks/todo.md", "3.0 list\n")
        self.write("ops/gtd/todo.md", "3.1 list\n")
        with self.assertRaises(ValueError):
            yar.migrate(self.root, apply=True)
        self.assertFalse((self.root / "context/todo/todo.md").exists())
        self.assertFalse((self.root / ".yar/backups").exists())

    def test_invalid_legacy_json_stops_before_any_move(self):
        self.write("ops/gtd/todo.md", "Real promise\n")
        self.write("ops/gtd/review/queues.json", "invalid json")
        with self.assertRaises(ValueError):
            yar.migrate(self.root, apply=True)
        self.assertTrue((self.root / "ops/gtd/todo.md").is_file())
        self.assertFalse((self.root / "context/todo/todo.md").exists())
        self.assertFalse((self.root / ".yar/backups").exists())

    def test_failed_migration_restores_all_originals(self):
        self.write("ops/gtd/todo.md", "Real promise\n")
        self.write("ops/gtd/review/queues.json", json.dumps({"closures": "ops/gtd/review/custom.md", "insights": "ops/gtd/review/ideas.md"}))
        self.write("ops/gtd/review/custom.md", "Candidate only\n")
        self.write("ops/gtd/review/ideas.md", "Unconfirmed idea\n")
        self.write("tasks/Work/input.txt", "raw")
        before = {p.relative_to(self.root): p.read_bytes() for p in self.root.rglob("*") if p.is_file()}
        with patch.object(yar, "initialize", side_effect=OSError("simulated initialization failure")):
            with self.assertRaises(OSError):
                yar.migrate(self.root, apply=True)
        for path, data in before.items():
            self.assertEqual((self.root / path).read_bytes(), data)
        self.assertFalse((self.root / "context/todo/review/queues.json").exists())
        self.assertFalse((self.root / "context/projects/Work/input.txt").exists())

    def test_symlink_legacy_source_is_not_moved(self):
        self.write("external.txt", "original")
        (self.root / "ops/gtd").mkdir(parents=True)
        (self.root / "ops/gtd/todo.md").symlink_to(self.root / "external.txt")
        with self.assertRaises(ValueError):
            yar.migrate(self.root, apply=True)
        self.assertEqual((self.root / "external.txt").read_text(), "original")

    def test_distribution_contract_and_data_exclusions(self):
        self.assertEqual((REPO / "AGENTS.md").read_bytes(), (REPO / "CLAUDE.md").read_bytes())
        private = [
            "inbox/Client/input.pdf",
            "inbox/processed/note.txt",
            "context/projects/Client/README.md",
            "context/todo/todo.md",
            "context/todo/review/closures.md",
            "context/meetings/index.json",
            "context/me/profile.md",
            "context/me/preferences.md",
            "context/me.md",
            "ops/gtd/todo.md",
            "ops/tasks/todo.md",
            "tasks/Client/input.pdf",
            ".yar/installed.md",
            "demos/test/README.md",
            "system/scripts/plaud_sync/state.json",
        ]
        result = subprocess.run(
            ["git", "check-ignore", "--no-index", "--stdin"],
            cwd=REPO,
            input="\n".join(private) + "\n",
            text=True,
            capture_output=True,
            check=True,
        )
        self.assertEqual(set(result.stdout.splitlines()), set(private))

    def test_email_fetcher_paths_resolve_to_context_meetings(self):
        fetch_spec = importlib.util.spec_from_file_location(
            "fetch_paths",
            REPO / "system/scripts/email_transcript_fetcher/paths.py",
        )
        paths = importlib.util.module_from_spec(fetch_spec)
        fetch_spec.loader.exec_module(paths)
        yar.initialize(self.root)
        inbox = self.root / "custom/import/inbox"
        actual, processed = paths.transcript_paths({"MEETINGS_INBOX": str(inbox)})
        self.assertEqual(actual, inbox)
        self.assertEqual(processed, self.root / "context/meetings/processed")
        explicit = self.root / "other-processed"
        self.assertEqual(
            paths.transcript_paths({"MEETINGS_INBOX": str(inbox), "MEETINGS_PROCESSED": str(explicit)})[1],
            explicit,
        )
        for config in [{}, {"MEETINGS_INBOX": " "}, {"MEETINGS_INBOX": "relative/path"}]:
            with self.assertRaises(ValueError):
                paths.transcript_paths(config)

    def test_plaud_sync_helpers(self):
        plaud_spec = importlib.util.spec_from_file_location(
            "plaud_sync",
            REPO / "system/scripts/plaud_sync/sync_plaud.py",
        )
        ps = importlib.util.module_from_spec(plaud_spec)
        plaud_spec.loader.exec_module(ps)
        yar.initialize(self.root)
        inbox_dir, processed_dir, index_path = ps.meeting_paths(self.root)
        self.assertEqual(inbox_dir, self.root / "context/meetings/inbox")
        self.assertEqual(processed_dir, self.root / "context/meetings/processed")
        self.assertEqual(ps.sanitize_filename("12-11: A/B*C?"), "12-11 A B C")
        rendered = ps.render_transcript([
            {"start_time": 65000, "speaker": "Speaker 1", "content": "Hello"},
            {"start_time": 125000, "speaker": "Speaker 2", "content": "World"},
        ])
        self.assertEqual(rendered, "01:05 Speaker 1\nHello\n02:05 Speaker 2\nWorld\n")
        index_path.write_text(json.dumps([{"source_id": "f_abc", "file": "x.txt"}]))
        self.assertEqual(ps.known_index_source_ids(index_path), {"f_abc"})


if __name__ == "__main__":
    unittest.main()
