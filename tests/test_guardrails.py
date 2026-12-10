import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from data_model import create_database
from engine import analyze
from guardrails import GuardrailError, equivalent, execute_readonly


class GuardrailTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        (Path(__file__).resolve().parents[1] / "data").mkdir(exist_ok=True)
        cls.tmp = tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parents[1] / "data")
        cls.path = create_database(Path(cls.tmp.name) / "fixture.sqlite3")

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_row_limit_is_reported(self):
        result = execute_readonly(self.path, "SELECT shipment_id FROM shipments", row_limit=3)
        self.assertEqual(len(result["rows"]), 3)
        self.assertTrue(result["truncated"])

    def test_heavy_allowed_join_is_interrupted(self):
        with self.assertRaises(GuardrailError):
            execute_readonly(
                self.path,
                "SELECT SUM(a.revenue_usd*b.revenue_usd) FROM shipments a CROSS JOIN shipments b",
                instruction_budget=3000,
            )

    def test_safe_cte_is_allowed(self):
        result = execute_readonly(
            self.path,
            "WITH x AS (SELECT status FROM shipments) SELECT status,COUNT(*) FROM x GROUP BY status",
        )
        self.assertEqual(len(result["rows"]), 3)

    def test_private_table_is_denied_inside_union(self):
        with self.assertRaises(GuardrailError):
            execute_readonly(
                self.path,
                "SELECT account_label FROM customers UNION SELECT note FROM internal_notes",
            )

    def test_unknown_column_is_rejected(self):
        with self.assertRaises(GuardrailError):
            execute_readonly(self.path, "SELECT hallucinated_revenue FROM shipments")

    def test_duplicate_rows_are_not_discarded(self):
        self.assertFalse(
            equivalent(
                {"columns": ["x"], "rows": [[1], [1]], "truncated": False},
                {"columns": ["x"], "rows": [[1]], "truncated": False},
            )
        )

    def test_truncated_results_cannot_be_verified(self):
        result = {"columns": ["x"], "rows": [[1]], "truncated": True}
        self.assertFalse(equivalent(result, result))

    def test_readonly_database_does_not_change(self):
        before = self.path.read_bytes()
        with self.assertRaises(GuardrailError):
            execute_readonly(self.path, "DELETE FROM shipments")
        self.assertEqual(before, self.path.read_bytes())

    def test_wrong_result_is_withheld(self):
        result = analyze(self.path, "What is total revenue?", candidate_sql="SELECT 42")
        self.assertEqual(result["status"], "review")
        self.assertEqual(result["rows"], [])

    def test_empty_question_and_unknown_mode(self):
        with self.assertRaises(ValueError):
            analyze(self.path, "")
        with self.assertRaises(ValueError):
            analyze(self.path, "Revenue", mode="cloud")

    def test_unknown_constraints_abstain(self):
        for question in [
            "Revenue in France",
            "Revenue above ten dollars",
            "Revenue before June",
            "Sales by port",
        ]:
            with self.subTest(question=question):
                self.assertEqual(analyze(self.path, question)["status"], "clarify")

    def test_model_contract_json_rejected_when_invalid(self):
        from unittest.mock import patch
        import os
        import engine

        class Response:
            def __enter__(self):
                return self

            def __exit__(self, *args):
                pass

            def read(self, limit):
                return b'{"response":"{\\"sql\\":42}"}'

        class Opener:
            def open(self, *args, **kwargs):
                return Response()

        with patch.dict(os.environ, {"QUERYGUARD_MODEL": "fixture"}), patch.object(
            engine.urllib.request, "build_opener", return_value=Opener()
        ):
            with self.assertRaises(ValueError):
                engine.generate_local("Revenue", engine.resolve("Revenue"))


if __name__ == "__main__":
    unittest.main()
