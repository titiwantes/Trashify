import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().with_name("trashify.py")


class TrashifyTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.cwd = Path(tmp.name)

    def run_cli(self, *args, code=0, answer=""):
        result = subprocess.run(
            [sys.executable, str(SCRIPT), *args],
            cwd=self.cwd,
            input=answer,
            capture_output=True,
            text=True,
        )
        self.assertNotIn("Traceback", result.stderr)
        self.assertEqual(result.returncode, code, result.stderr)
        return result

    def write(self, path, content="x"):
        target = self.cwd / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content)
        return target

    def trashed(self):
        return sorted(p.name.split("-", 1)[1] for p in self.entries())

    def entries(self):
        return [p for p in (self.cwd / ".trash").iterdir() if p.name != ".info"]

    def test_removes_the_requested_file_not_its_namesake(self):
        wanted = self.write("sub/a.txt", "sub")
        namesake = self.write("a.txt", "cwd")
        self.run_cli("sub/a.txt")
        self.assertFalse(wanted.exists())
        self.assertEqual(namesake.read_text(), "cwd")
        (moved,) = self.entries()
        self.assertEqual(moved.read_text(), "sub")

    def test_directory_requires_recursive_even_with_force(self):
        kept = self.write("full/x")
        for flags in ([], ["-f"]):
            result = self.run_cli(*flags, "full", code=1)
            self.assertIn("Is a directory", result.stderr)
        self.assertTrue(kept.exists())
        self.run_cli("-r", "full")
        self.assertEqual(self.trashed(), ["full"])

    def test_dir_flag_only_removes_empty_directories(self):
        self.write("full/x")
        (self.cwd / "empty").mkdir()
        result = self.run_cli("-d", "full", "empty", code=1)
        self.assertIn("Directory not empty", result.stderr)
        self.assertEqual(self.trashed(), ["empty"])

    def test_trailing_slash(self):
        self.write("full/x")
        self.run_cli("-r", "full/")
        self.assertEqual(self.trashed(), ["full"])

    def test_broken_symlink_can_be_removed_and_listed(self):
        os.symlink("nowhere", self.cwd / "link")
        self.run_cli("link")
        self.assertFalse(os.path.lexists(self.cwd / "link"))
        self.assertIn("link", self.run_cli("--list").stdout)

    def test_symlink_to_directory_leaves_the_target(self):
        kept = self.write("full/x")
        os.symlink("full", self.cwd / "link")
        self.run_cli("link")
        self.assertTrue(kept.exists())
        self.assertEqual(self.trashed(), ["link"])

    def test_list_without_trash(self):
        self.assertIn("Trash is empty", self.run_cli("--list").stdout)

    def test_missing_file_fails_but_others_are_removed(self):
        self.write("a.txt")
        result = self.run_cli("nope", "a.txt", code=1)
        self.assertIn("No such file", result.stderr)
        self.assertEqual(self.trashed(), ["a.txt"])
        self.run_cli("-f", "nope")

    def test_refuses_the_trash_and_its_parents(self):
        kept = self.write("a.txt")
        for path in (".trash", ".", "..", "/"):
            self.run_cli("-r", path, code=1)
        self.assertTrue(kept.exists())

    def test_restore_to_original_path(self):
        target = self.write("sub/a-b.txt", "sub")
        self.run_cli("sub/a-b.txt")
        target.parent.rmdir()
        self.assertIn("sub/a-b.txt", self.run_cli("--list").stdout)
        self.run_cli("--restore", "1")
        self.assertEqual(target.read_text(), "sub")
        self.assertEqual(self.entries(), [])
        self.assertEqual(list((self.cwd / ".trash/.info").iterdir()), [])

    def test_restore_several_ids_from_the_same_list(self):
        files = [self.write(name) for name in ("a", "b", "c")]
        self.run_cli("a", "b", "c")
        self.run_cli("--restore", "1", "3")
        self.assertEqual([f.exists() for f in files], [True, False, True])
        self.assertEqual(self.trashed(), ["b"])

    def test_restore_directory_and_broken_symlink(self):
        kept = self.write("full/x")
        os.symlink("nowhere", self.cwd / "link")
        self.run_cli("-r", "full/", "link")
        self.run_cli("--restore", "1", "2")
        self.assertTrue(kept.exists())
        self.assertEqual(os.readlink(self.cwd / "link"), "nowhere")

    def test_restore_never_overwrites(self):
        target = self.write("a.txt", "old")
        self.run_cli("a.txt")
        self.write("a.txt", "new")
        result = self.run_cli("--restore", "1", code=1)
        self.assertIn("File exists", result.stderr)
        self.assertEqual(target.read_text(), "new")
        self.assertEqual(self.trashed(), ["a.txt"])

    def test_restore_unknown_id(self):
        self.run_cli("--restore", "1", code=1)
        self.write("a.txt")
        self.run_cli("a.txt")
        self.run_cli("--restore", "0", code=1)
        self.run_cli("--restore", "2", "1", code=1)
        self.assertTrue((self.cwd / "a.txt").exists())

    def test_restore_item_without_saved_path_to_current_directory(self):
        self.write(".trash/1.5-old.txt", "old")
        self.run_cli("--restore", "1")
        self.assertEqual((self.cwd / "old.txt").read_text(), "old")

    def test_empty_asks_for_confirmation(self):
        self.write("a.txt")
        self.run_cli("a.txt")
        for answer in ("", "\n", "n\n"):
            self.run_cli("--empty", code=1, answer=answer)
        self.assertEqual(self.trashed(), ["a.txt"])
        self.run_cli("--empty", answer="y\n")
        self.assertEqual(self.entries(), [])
        self.assertEqual(list((self.cwd / ".trash/.info").iterdir()), [])

    def test_empty_force_keeps_symlink_targets(self):
        kept = self.write("kept/x")
        self.write("full/x")
        os.symlink("../kept", self.cwd / "link")
        os.symlink("nowhere", self.cwd / "broken")
        self.run_cli("-r", "full", "link", "broken")
        self.run_cli("--empty", "-f")
        self.assertEqual(self.entries(), [])
        self.assertTrue(kept.exists())

    def test_empty_rejects_files_and_other_modes(self):
        kept = self.write("a.txt")
        self.write("b.txt")
        self.run_cli("b.txt")
        for args in (["a.txt"], ["--list"], ["--restore", "1"]):
            self.run_cli("--empty", "-f", *args, code=2)
        self.assertTrue(kept.exists())
        self.assertEqual(self.trashed(), ["b.txt"])

    def test_empty_without_trash(self):
        self.assertIn("Trash is empty", self.run_cli("--empty").stdout)


if __name__ == "__main__":
    unittest.main()
