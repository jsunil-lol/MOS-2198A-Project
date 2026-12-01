"""Tests for the activity log (activity_log.py) and where it is hooked in.

Every test writes to a temporary folder, never to the real logs/ folder. No API
key or money is needed: Claude is replaced by a fake.

Run from the project folder:
    python -m unittest -v test_activity_log
"""

import json
import os
import tempfile
import unittest
from datetime import date
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace as NS
from unittest import mock

import activity_log
import claude_client
from email_extraction import DelayFacts
from pipeline import explain_from_facts

SECRET = "sk-test-secret-123"


class LogCase(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "logs" / "activity.jsonl"
        patch = mock.patch.object(activity_log, "LOG_PATH", self.path)
        patch.start()
        self.addCleanup(patch.stop)
        env = mock.patch.dict(os.environ, {"ANTHROPIC_API_KEY": SECRET})
        env.start()
        self.addCleanup(env.stop)


class WritingTests(LogCase):
    def test_an_event_is_saved_with_a_time_a_kind_and_its_details(self):
        # Breaks if: nothing is written, or the entry cannot be read back.
        activity_log.log_event("note", email="PO-2841 is late", count=3)

        (event,) = activity_log.read_events()

        self.assertEqual(event["kind"], "note")
        self.assertEqual(event["details"], {"email": "PO-2841 is late", "count": 3})
        self.assertRegex(event["timestamp"], r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}")

    def test_events_are_kept_in_order_one_line_each(self):
        # Breaks if: a later event overwrites an earlier one, so history is lost.
        activity_log.log_event("first")
        activity_log.log_event("second")

        self.assertEqual([e["kind"] for e in activity_log.read_events()], ["first", "second"])
        self.assertEqual(len(self.path.read_text(encoding="utf-8").splitlines()), 2)

    def test_dates_and_money_do_not_break_saving(self):
        # Breaks if: a date or Decimal from the calculations crashes the demo.
        activity_log.log_event("calc", arrives=date(2026, 11, 23), cost=Decimal("120.00"))

        (event,) = activity_log.read_events()

        self.assertEqual(event["details"], {"arrives": "2026-11-23", "cost": "120.00"})

    def test_the_api_key_is_never_written_even_inside_other_text(self):
        # Breaks if: a key pasted into an error message ends up in the file.
        activity_log.log_event("oops", error=f"rejected key {SECRET}", nested={"x": [SECRET]})

        text = self.path.read_text(encoding="utf-8")

        self.assertNotIn(SECRET, text)
        self.assertIn("[redacted]", text)

    def test_a_log_that_cannot_be_written_never_crashes_the_app(self):
        # Breaks if: a full disk or a locked folder stops the demo mid-presentation.
        blocker = self.path.parent.parent / "blocker"
        blocker.parent.mkdir(parents=True, exist_ok=True)
        blocker.write_text("a file, not a folder")
        with mock.patch.object(activity_log, "LOG_PATH", blocker / "activity.jsonl"):
            activity_log.log_event("note")  # must not raise

    def test_reading_when_nothing_was_logged_gives_an_empty_list(self):
        # Breaks if: the first run crashes because there is no file yet.
        self.assertEqual(activity_log.read_events(), [])


class FakeSdkClient:
    def __init__(self, reply):
        self.reply = reply
        self.messages = NS(create=self._create)

    def _create(self, **kwargs):
        if isinstance(self.reply, Exception):
            raise self.reply
        return self.reply


def fake_response(text="the reply"):
    return NS(stop_reason="end_turn", content=[NS(type="text", text=text)],
              usage=NS(input_tokens=2000, output_tokens=1000))


class ClaudeCallLoggingTests(LogCase):
    def ask(self, sdk_reply, **kwargs):
        with mock.patch.object(claude_client, "get_client", return_value=FakeSdkClient(sdk_reply)):
            return claude_client.ask_claude("the email text", system="the rules", **kwargs)

    def test_every_call_logs_what_was_sent_and_what_came_back(self):
        # Breaks if: a person cannot see exactly what Claude was asked and said.
        reply = self.ask(fake_response("the reply"))

        (event,) = activity_log.read_events()

        self.assertEqual(reply, "the reply")
        self.assertEqual(event["kind"], "claude_call")
        self.assertEqual(event["details"]["prompt"], "the email text")
        self.assertEqual(event["details"]["system"], "the rules")
        self.assertEqual(event["details"]["reply"], "the reply")
        self.assertEqual(event["details"]["input_tokens"], 2000)
        self.assertEqual(event["details"]["output_tokens"], 1000)

    def test_a_failed_call_is_logged_and_the_same_error_still_raised(self):
        # Breaks if: failures vanish from the record, or the error type changes
        # (Will's screen catches the original types).
        with self.assertRaises(TimeoutError):
            self.ask(TimeoutError("hung"))

        (event,) = activity_log.read_events()
        self.assertEqual(event["kind"], "claude_error")
        self.assertEqual(event["details"]["error_type"], "TimeoutError")


class PipelineLoggingTests(LogCase):
    def facts(self, needs_review, issues=()):
        return DelayFacts("Maple Industrial Parts", "PO-2841", "BRG-6204", 100,
                          date(2026, 11, 19), date(2026, 11, 23), needs_review, tuple(issues))

    def test_flagged_facts_log_the_reason_the_run_stopped(self):
        # Breaks if: a run that stopped for human review leaves no trace of why.
        flagged = self.facts(True, ["revised_arrival_on was not found in the email."])

        explain_from_facts(flagged, lambda facts: None, ask=lambda *a, **k: "")

        (event,) = activity_log.read_events()
        self.assertEqual(event["kind"], "pipeline_result")
        self.assertTrue(event["details"]["needs_review"])
        self.assertEqual(event["details"]["issues"],
                         ["revised_arrival_on was not found in the email."])
        self.assertEqual(event["details"]["po_number"], "PO-2841")

    def test_a_calculation_error_is_logged_as_a_flag(self):
        # Breaks if: impact.py failing leaves nothing in the record.
        def broken(facts):
            raise ValueError("Customer order IDs must be unique")

        explain_from_facts(self.facts(False), broken, ask=lambda *a, **k: "")

        (event,) = activity_log.read_events()
        self.assertTrue(event["details"]["needs_review"])
        self.assertIn("unique", event["details"]["issues"][0])


if __name__ == "__main__":
    unittest.main()
