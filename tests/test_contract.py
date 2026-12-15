import json
import unittest
from pathlib import Path

from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[1]


def load(folder):
    return json.loads((ROOT / folder / "list_my_tasks.json").read_text(encoding="utf-8"))


class TaskContractTest(unittest.TestCase):
    def test_openapi(self):
        spec = json.loads((ROOT / "openapi/task-counts.json").read_text())
        operation = spec["paths"]["/api/v1/me/task-counts"]["get"]
        self.assertEqual(operation["operationId"], load("contracts")["name"])
        schema = operation["responses"]["200"]["content"]["application/json"]["schema"]
        self.assertEqual(schema["$ref"], "../contracts/list_my_tasks.json#/outputSchema")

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
