import json
import unittest
from pathlib import Path

from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[1]


def load(folder):
    return json.loads((ROOT / folder / "list_my_tasks.json").read_text(encoding="utf-8"))


class TaskContractTest(unittest.TestCase):
    def test_examples(self):
        contract = load("contracts")
        validators = {}
        for field in ("input", "output"):
            schema = contract[field + "Schema"]
            Draft202012Validator.check_schema(schema)
            validators[field] = Draft202012Validator(schema)
        examples = load("examples")
        self.assertTrue(examples)
        for case in examples:
            with self.subTest(case=case["case"]):
                checks = [v.is_valid(case[k]) for k, v in validators.items() if k in case]
                self.assertTrue(checks)
                self.assertEqual(all(checks), case["valid"])


if __name__ == "__main__":
    unittest.main()
