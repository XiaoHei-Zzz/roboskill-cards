import tempfile
from pathlib import Path
import unittest

from roboskill.schema import validate_card


class ValidationTests(unittest.TestCase):
    def test_valid_card_passes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "assets").mkdir()
            (root / "assets" / "demo.svg").write_text("<svg/>", encoding="utf-8")
            card = root / "skill.yaml"
            card.write_text(
                """
version: "0.1"
development_stage: "0.1"
name: push-button
summary: Press a button.
embodiment:
  robot: franka-panda
task:
  type: manipulation
inputs:
  observation: rgb
outputs:
  action: delta-ee
datasets:
  - local/demo
metrics:
  success_rate: 0.8
assets:
  demo: assets/demo.svg
failure_modes:
  - missed contact
limitations:
  - synthetic test
references:
  - https://example.com
repro_steps:
  - roboskill validate skill.yaml
""",
                encoding="utf-8",
            )
            result = validate_card(card, strict=True)
            self.assertTrue(result.ok, [issue.line() for issue in result.issues])

    def test_missing_asset_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            card = Path(tmp) / "skill.yaml"
            card.write_text(
                """
version: "0.1"
development_stage: "0.1"
name: push-button
summary: Press a button.
embodiment:
  robot: franka-panda
task:
  type: manipulation
inputs:
  observation: rgb
outputs:
  action: delta-ee
datasets:
  - local/demo
metrics:
  success_rate: 0.8
assets:
  demo: assets/missing.svg
failure_modes:
  - missed contact
limitations:
  - synthetic test
references:
  - https://example.com
repro_steps:
  - roboskill validate skill.yaml
""",
                encoding="utf-8",
            )
            result = validate_card(card)
            self.assertFalse(result.ok)
            self.assertTrue(any(issue.field == "assets.demo" for issue in result.issues))


if __name__ == "__main__":
    unittest.main()
