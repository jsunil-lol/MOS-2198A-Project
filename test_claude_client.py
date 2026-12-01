"""Tests for claude_client.py: reliability settings and usage/cost tracking.

The real Claude service is replaced by a fake client, so no API key or money is
needed. Prices are checked against hand-worked figures from the published
per-million-token prices (Haiku 5.5: $0.10 in / $0.50 out).

Run from the project folder:
    python -m unittest -v test_claude_client
"""

import os
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace as NS
from unittest import mock

import activity_log
import claude_client


def fake_response(text="hi", input_tokens=2000, output_tokens=1000, stop_reason="end_turn"):
    return NS(
        stop_reason=stop_reason,
        content=[NS(type="text", text=text)],
        usage=NS(input_tokens=input_tokens, output_tokens=output_tokens),
    )


class FakeSdkClient:
    def __init__(self, *responses):
        self.responses = list(responses)
        self.messages = NS(create=self._create)

    def _create(self, **kwargs):
        reply = self.responses.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return reply


class ClientCase(unittest.TestCase):
    """Gives every test a key, a known model and an empty usage log."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()  # keep test runs out of the real log
        self.addCleanup(folder.cleanup)
        log = mock.patch.object(activity_log, "LOG_PATH", Path(folder.name) / "activity.jsonl")
        log.start()
        self.addCleanup(log.stop)
        env = mock.patch.dict(os.environ, {"ANTHROPIC_API_KEY": "test-key"})
        env.start()
        self.addCleanup(env.stop)
        model = mock.patch.object(claude_client, "MODEL", "claude-haiku-5-5")
        model.start()
        self.addCleanup(model.stop)
        claude_client.reset_usage()
        self.addCleanup(claude_client.reset_usage)

    def ask_with(self, *responses, **kwargs):
        client = FakeSdkClient(*responses)
        with mock.patch.object(claude_client, "get_client", return_value=client):
            return claude_client.ask_claude("prompt", **kwargs)


class ReliabilitySettingsTests(unittest.TestCase):
    def test_client_is_built_with_retries_and_a_short_timeout(self):
        # Breaks if: a hung call can freeze the demo for the default 10 minutes,
        # or temporary failures are not retried.
        with mock.patch.object(claude_client.anthropic, "Anthropic") as sdk:
            claude_client.get_client()

        settings = sdk.call_args.kwargs
        self.assertGreaterEqual(settings["max_retries"], 1)
        self.assertLessEqual(settings["timeout"], 120)


class UsageTrackingTests(ClientCase):
    def test_reply_text_is_still_returned_unchanged(self):
        # Breaks if: tracking changes what Will's and your code receive.
        self.assertEqual(self.ask_with(fake_response("Connection OK")), "Connection OK")

    def test_one_call_records_tokens_and_cost(self):
        # Hand check: 2000 in x $0.10/1M = $0.0002; 1000 out x $0.50/1M = $0.0005.
        self.ask_with(fake_response(input_tokens=2000, output_tokens=1000))

        summary = claude_client.usage_summary()

        self.assertEqual(summary.calls, 1)
        self.assertEqual(summary.input_tokens, 2000)
        self.assertEqual(summary.output_tokens, 1000)
        self.assertEqual(summary.estimated_cost_usd, Decimal("0.0007"))

    def test_calls_add_up(self):
        # Breaks if: only the latest call is kept, so cost per email is wrong.
        self.ask_with(fake_response(input_tokens=2000, output_tokens=1000))
        self.ask_with(fake_response(input_tokens=4000, output_tokens=0))

        summary = claude_client.usage_summary()

        self.assertEqual(summary.calls, 2)
        self.assertEqual(summary.input_tokens, 6000)
        self.assertEqual(summary.output_tokens, 1000)
        self.assertEqual(summary.estimated_cost_usd, Decimal("0.0011"))  # 0.0007 + 0.0004

    def test_a_refused_request_is_still_counted_and_still_declines(self):
        # Breaks if: a refusal (which is still billed) disappears from the cost.
        text = self.ask_with(fake_response(stop_reason="refusal"))

        self.assertEqual(text, "Claude declined this request.")
        self.assertEqual(claude_client.usage_summary().calls, 1)

    def test_a_failed_call_raises_the_same_error_and_is_not_counted(self):
        # Breaks if: errors are swallowed or wrapped (Will's screen catches the
        # original types), or a failed call is billed in the summary.
        with self.assertRaises(TimeoutError):
            self.ask_with(TimeoutError("hung"))

        self.assertEqual(claude_client.usage_summary().calls, 0)

    def test_a_model_without_a_known_price_gives_no_cost_not_a_wrong_one(self):
        # Breaks if: an unknown model is silently priced at $0 on the ROI slide.
        with mock.patch.object(claude_client, "MODEL", "claude-some-future-model"):
            self.ask_with(fake_response())

        summary = claude_client.usage_summary()

        self.assertEqual(summary.input_tokens, 2000)
        self.assertIsNone(summary.estimated_cost_usd)

    def test_reset_starts_the_count_again(self):
        # Breaks if: a new demo run starts with the last run's totals.
        self.ask_with(fake_response())

        claude_client.reset_usage()

        summary = claude_client.usage_summary()
        self.assertEqual((summary.calls, summary.input_tokens, summary.output_tokens), (0, 0, 0))
        self.assertEqual(summary.estimated_cost_usd, Decimal("0"))


if __name__ == "__main__":
    unittest.main()
