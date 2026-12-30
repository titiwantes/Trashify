import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


class TrashifyTestCase(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.cwd = Path(tmp.name)

    def run_cli(self, *args, code=0, answer=""):
        result = subprocess.run(
            [sys.executable, "-m", "trashify", *args],
            cwd=self.cwd,
            input=answer,
            capture_output=True,
            text=True,
            check=False,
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
