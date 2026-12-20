from pathlib import Path
import subprocess
import tempfile
import unittest

from visual_snapshot_drift import check


class DriftTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.git("init", "-q")
        self.write("screen.png", "old pixels")
        self.write("view.js", "old nav")
        self.write("docs.md", "docs")
        self.commit()

    def git(self, *args):
        subprocess.run(["git", "-C", str(self.root), "-c", "user.name=test",
                        "-c", "user.email=test@example.test", "-c", "commit.gpgsign=false", *args],
                       check=True, capture_output=True)
    def write(self, name, data):
        (self.root / name).write_text(data, encoding="utf-8")
    def commit(self):
        self.git("add", ".")
        self.git("commit", "-qm", "fixture change")

    def test_source_change_flags_refresh_clears(self):
        self.write("view.js", "new nav")
        self.commit()
        self.assertEqual(check(self.root,"screen.png",["view.js"])["changed"], ["view.js"])
        self.write("screen.png", "new pixels")
        self.commit()
        self.assertFalse(check(self.root,"screen.png",["view.js"])["review_needed"])

    def test_unrelated_and_net_reverted_changes_do_not_flag(self):
        self.write("view.js", "new nav")
        self.commit()
        self.write("view.js", "old nav")
        self.write("docs.md", "new docs")
        self.commit()
        self.assertFalse(check(self.root,"screen.png",["view.js"])["review_needed"])

    def test_missing_and_ambiguous_scope_rejected(self):
        for image, watch in [("missing.png", ["view.js"]), ("screen.png", ["typo"]),
                             ("screen.png", ["screen.png"]), ("screen.png", ["../view.js"])]:
            with self.assertRaises(ValueError):
                check(self.root,image,watch)


if __name__ == "__main__":
    unittest.main()
