import unittest

from roboskill.yamlish import parse


class YamlishTests(unittest.TestCase):
    def test_parses_nested_skill_subset(self):
        data = parse(
            """
version: "0.1"
name: push-button
inputs:
  observation: rgb
datasets:
  - local/demo
metrics:
  success_rate: 0.86
"""
        )
        self.assertEqual(data["version"], "0.1")
        self.assertEqual(data["inputs"]["observation"], "rgb")
        self.assertEqual(data["datasets"], ["local/demo"])
        self.assertEqual(data["metrics"]["success_rate"], 0.86)


if __name__ == "__main__":
    unittest.main()
