import os

from tests.helpers import TrashifyTestCase


class EmptyTest(TrashifyTestCase):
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
