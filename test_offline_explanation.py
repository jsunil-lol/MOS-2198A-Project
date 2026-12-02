"""Tests for offline_explanation.explain_without_ai (no Claude involved).

Run:  .venv/bin/python -m unittest test_offline_explanation -v
"""

import unittest
from datetime import date
from decimal import Decimal
from pathlib import Path

from impact import CustomerOrder, RecoveryOption, Shipment, analyze_disruption
from offline_explanation import explain_without_ai
from scenario_loader import analyze_scenario

SCENARIO = Path(__file__).parent / "data" / "demo_scenario.json"
WED, THU, FRI, MON = date(2026, 11, 18), date(2026, 11, 19), date(2026, 11, 20), date(2026, 11, 23)


def analyze(on_hand, *options):
    return analyze_disruption(
        as_of=WED, on_hand=on_hand,
        orders=[CustomerOrder("CO-1", 100, FRI)],
        delayed_shipment=Shipment(100, MON, Decimal("10")),
        options=options,
    )


class ExplainWithoutAI(unittest.TestCase):
    def test_sample_scenario_recommends_northline_and_explains_the_trade_off(self):
        analysis = analyze_scenario(
            {"po_number": "PO-2841", "part_number": "BRG-6204",
             "quantity": 100, "revised_arrival_on": "2026-11-23"},
            SCENARIO,
        )
        text = explain_without_ai(analysis, "CAD")
        self.assertIn("Buy from Northline Bearings", text)
        self.assertIn("CAD 120.00 extra", text)
        self.assertIn("60 units short on order CO-1001", text)
        self.assertIn("Lakeshore Components costs less (CAD 40.00 extra)", text)
        self.assertIn("20 units short on order CO-1001", text)

    def test_waiting_is_recommended_when_it_meets_every_deadline(self):
        text = explain_without_ai(analyze(100), "CAD")
        self.assertIn("Wait for the original shipment", text)

    def test_says_a_person_must_decide_when_nothing_works(self):
        late = RecoveryOption("Slow Co", Shipment(50, MON, Decimal("11")))
        self.assertIn("A person must decide", explain_without_ai(analyze(0, late)))

    def test_no_cheaper_sentence_when_the_choice_is_the_cheapest(self):
        fast = RecoveryOption("Fast Co", Shipment(100, THU, Decimal("10.50")))
        text = explain_without_ai(analyze(0, fast), "CAD")
        self.assertIn("Buy from Fast Co", text)
        self.assertNotIn("costs less", text)


if __name__ == "__main__":
    unittest.main()
