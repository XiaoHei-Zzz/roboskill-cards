import tempfile
from pathlib import Path
import unittest

from roboskill.cli import main


class CliTests(unittest.TestCase):
    def test_init_validate_render_gallery(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.assertEqual(main(["init", "push-button", "--out", str(root / "skills")]), 0)
            card = root / "skills" / "push-button" / "skill.yaml"
            self.assertTrue(card.exists())
            self.assertEqual(main(["validate", str(card), "--strict"]), 0)
            self.assertEqual(main(["render", str(card), "--out", str(root / "card.html")]), 0)
            self.assertTrue((root / "card.html").exists())
            self.assertEqual(main(["gallery", str(root / "skills"), "--out", str(root / "site")]), 0)
            self.assertTrue((root / "site" / "index.html").exists())

    def test_diff_reports_change(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            main(["init", "push-button", "--out", str(root)])
            old = root / "push-button" / "skill.yaml"
            new = root / "new.yaml"
            text = old.read_text(encoding="utf-8").replace("success_rate: 0.0", "success_rate: 0.5")
            new.write_text(text, encoding="utf-8")
            self.assertEqual(main(["diff", str(old), str(new)]), 1)


if __name__ == "__main__":
    unittest.main()
