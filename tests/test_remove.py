import os

from tests.helpers import TrashifyTestCase


class RemoveTest(TrashifyTestCase):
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
