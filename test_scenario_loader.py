import unittest
from datetime import date
from decimal import Decimal
from pathlib import Path

from impact import OrderImpact
from scenario_loader import analyze_scenario


SCENARIO_PATH = Path(__file__).resolve().parent / "data" / "demo_scenario.json"


class ScenarioLoaderTests(unittest.TestCase):
    def setUp(self):
        self.confirmed = {
            "po_number": "PO-2841",
            "part_number": "BRG-6204",
            "quantity": 100,
            "revised_arrival_on": date(2026, 11, 23),
        }

    def test_loads_expected_demo_results(self):
        result = analyze_scenario(self.confirmed, SCENARIO_PATH)
        self.assertEqual(result.baseline[0], OrderImpact("CO-1001", 60, date(2026, 11, 23)))
        fast, partial = result.options
        self.assertEqual(fast.incremental_cost, Decimal("120.00"))
        self.assertEqual(fast.orders[0].shortage_at_due_date, 0)
        self.assertEqual(partial.incremental_cost, Decimal("40.00"))
        self.assertEqual(partial.orders[0].shortage_at_due_date, 20)

    def test_uses_confirmed_arrival_instead_of_preloaded_arrival(self):
        self.confirmed["revised_arrival_on"] = "2026-11-19"
        result = analyze_scenario(self.confirmed, SCENARIO_PATH)
        self.assertEqual(result.baseline[0], OrderImpact("CO-1001", 0, date(2026, 11, 19)))

    def test_rejects_unmatched_or_incomplete_confirmation(self):
        for field, value in (
            ("po_number", "PO-OTHER"),
            ("part_number", "OTHER-PART"),
            ("quantity", None),
            ("quantity", True),
            ("quantity", 40),
            ("revised_arrival_on", None),
            ("revised_arrival_on", "2026-02-30"),
        ):
            with self.subTest(field=field, value=value):
                confirmed = dict(self.confirmed, **{field: value})
                with self.assertRaises(ValueError):
                    analyze_scenario(confirmed, SCENARIO_PATH)


if __name__ == "__main__":
    unittest.main()
