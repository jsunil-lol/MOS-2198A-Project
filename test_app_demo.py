"""End-to-end check of the Streamlit app, clicking through it like a presenter.

Run:  .venv/bin/python -m unittest test_app_demo -v

The main test runs the whole sample scenario with NO API key, which is the
project's definition of done. Claude is never called in these tests.
"""

import os
import unittest
from unittest import mock

from streamlit.testing.v1 import AppTest

import claude_client
import explanation


def run_app():
    at = AppTest.from_file("app.py", default_timeout=30)
    at.run()
    return at


def button(at, key):
    return at.button(key=key)


def page_text(at):
    parts = [e.value for kind in ("markdown", "success", "info", "warning", "error", "caption")
             for e in getattr(at, kind)]
    for table in at.dataframe:
        parts.append(table.value.to_string())
    return "\n".join(str(p) for p in parts)


class NoKeyFullScenario(unittest.TestCase):
    def setUp(self):
        patcher = mock.patch.dict(os.environ, {"ANTHROPIC_API_KEY": ""})
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_sample_scenario_runs_end_to_end_without_a_key(self):
        at = run_app()
        self.assertTrue(button(at, "extract").disabled)  # can't call Claude without a key

        button(at, "load_sample").click().run()
        button(at, "use_saved").click().run()
        self.assertEqual([t.value for t in at.text_input], ["PO-2841", "BRG-6204"])
        self.assertEqual(at.number_input[0].value, 100)
        self.assertEqual(str(at.date_input[0].value), "2026-11-23")

        at.button(key="FormSubmitter:confirm_delay-Confirm details").click().run()
        self.assertEqual(len(at.exception), 0, at.exception)
        text = page_text(at)

        # Step 2: impact if we wait
        self.assertIn("CO-1001** is 60 units short", text)
        # Step 3: all three options with the right costs
        self.assertIn("CAD 0.00", text)
        self.assertIn("CAD 40.00", text)
        self.assertIn("⭐ Northline Bearings", text)
        self.assertIn("CAD 120.00", text)
        # Step 4: recommendation and code-written explanation
        self.assertIn("Recommended: Northline Bearings", text)
        self.assertIn("written by code instead of Claude", text)
        self.assertIn("Buy from Northline Bearings", text)
        self.assertIn("Nothing is sent automatically", text)

    def test_manual_entry_works_and_wrong_details_are_caught(self):
        at = run_app()
        button(at, "manual").click().run()
        at.text_input[0].input("PO-9999")
        at.text_input[1].input("BRG-6204")
        at.number_input[0].set_value(100)
        import datetime
        at.date_input[0].set_value(datetime.date(2026, 11, 23))
        at.button(key="FormSubmitter:confirm_delay-Confirm details").click().run()
        self.assertEqual(len(at.exception), 0, at.exception)
        self.assertIn("don't match the demo scenario", page_text(at))


class WithKey(unittest.TestCase):
    def setUp(self):
        patcher = mock.patch.dict(os.environ, {"ANTHROPIC_API_KEY": "sk-ant-test-not-real"})
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_claude_explanation_is_shown_with_its_check(self):
        written = explanation.Explanation(
            recommendation="Buy 60 bearings from Northline Bearings for CAD 120.00 extra.",
            supplier_email_draft="Hello Maple Industrial, ...",
            customer_email_drafts=(explanation.CustomerDraft("CO-1001", "Order CO-1001 ..."),),
            needs_review=False, issues=(), recommended_supplier="Northline Bearings",
        )
        with mock.patch("explanation.explain_recovery", return_value=written):
            at = run_app()
            button(at, "load_sample").click().run()
            button(at, "use_saved").click().run()
            at.button(key="FormSubmitter:confirm_delay-Confirm details").click().run()
            button(at, "explain").click().run()
        self.assertEqual(len(at.exception), 0, at.exception)
        text = page_text(at)
        self.assertIn("Buy 60 bearings from Northline Bearings", text)
        self.assertIn("Checked: every number is from the calculations", text)


if __name__ == "__main__":
    unittest.main()
