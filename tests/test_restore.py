import os

from tests.helpers import TrashifyTestCase


class RestoreTest(TrashifyTestCase):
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
