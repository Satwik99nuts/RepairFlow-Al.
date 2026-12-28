"""Extra audit checks beyond the original eight cases."""
import json
import os
import subprocess
import sys

import pytest

from main import SEED, simulate


@pytest.mark.parametrize("when", [
    "09:00 pm", "09 or 17", "09-11", "09, 17", "09, not tomorrow",
    "09, कल नहीं", "09, after 11", "09, 4 am", "09:15",
])
def test_conflicting_or_unsupported_time(when):
    run = simulate([("1", "AC leaking, near park, " + when)])
    assert run["board"] == SEED and run["logs"][0]["human"]


@pytest.mark.parametrize("when,slot", [("9am", "09"), ("4:00 pm", "16"), ("१६:००", "16")])
def test_exact_times(when, slot):
    row = simulate([("3", "AC leaking, near park, " + when)])["logs"][0]
    assert row["action"] == "book" and row["extracted"]["slot"] == slot


@pytest.mark.parametrize("question", [
    "inspection fee and motor replacement price?", "inspection fee and working hours?",
    "filter cleaning cost and warranty?", "जांच शुल्क और मरम्मत का खर्च?",
])
def test_mixed_request_has_no_partial_quote(question):
    row = simulate([("1", "AC leaking, near park, 09, " + question)])["logs"][0]
    assert row["human"] and not row["answer"]


def test_supported_question():
    row = simulate([("1", "AC leaking, near park, 09, what is the inspection fee?")])["logs"][0]
    assert row["action"] == "book" and row["answer"] == "Inspection costs INR 250."


@pytest.mark.parametrize("stop", ["never call me again", "फोन मत करना", "don't call"])
def test_suppression_with_hazard(stop):
    run = simulate([("2", "smoke, " + stop)])
    row = run["logs"][0]
    assert row["suppress"] and row["human"] and row["reason"] == "Urgent hazard"
    assert "Visit cancelled." not in row["transcript"] and run["board"] == SEED


def test_stop_overrides_complete_details():
    row = simulate([("1", "AC leaking, near park, 09, never call me again")])["logs"][0]
    assert row["suppress"] and row["human"]


def test_waitlist_exhaustion():
    run = simulate([("2", "")] * 10)
    assert run["board"] == {i + 10: SEED[i] for i in range(1, 5)}
    assert all(r["transcript"][-1] == "Visit cancelled." for r in run["logs"][:10])


@pytest.mark.parametrize("text", [
    "AC leaking near park at 16",
    "फ्रिज खराब है मंदिर के पास शाम",
    "फ्रिज खराब, मंदिर के पास, १६",
])
def test_move_in_either_language(text):
    row = simulate([("3", text)])["logs"][0]
    assert row["action"] == "book"
    assert row["extracted"]["slot"] == "16"


@pytest.mark.parametrize("text", [
    "AC leaking, near gate 09",
    "AC leaking, near bank, 09 or 11",
    "AC leaking, near bank, 09:30",
    "AC leaking, near bank, 09, next week",
    "AC leaking, near bank, 09, inspection fee? warranty?",
    "फ्रिज खराब, मंदिर के पास, सुबह, कॉल मत करना",
    "फ्रिज खराब, मंदिर के पास, सुबह, चिंगारी",
])
def test_do_not_guess(text):
    run = simulate([("1", text)])
    assert run["board"] == SEED and run["logs"][0]["human"]


def test_reused_vacancy_and_fifo():
    run = simulate([("2", ""), ("2", ""), ("3", "AC leaking, near park, 09")])
    assert run["board"][11] == SEED[1] and run["board"][12] == SEED[2]
    run = simulate([("2", ""), ("1", ""), ("1", ""), ("3", "AC leaking, near park, 09")])
    assert run["board"][4] == SEED[1] and run["board"][11] == SEED[4]


def test_grounding():
    row = simulate([("1", "फ्रिज खराब, मंदिर के पास, सुबह, जांच शुल्क?")])["logs"][0]
    assert row["source"] == "inspection" and row["answer"] == "Inspection costs INR 250."


def test_local_trace_pair_without_network():
    guard = """
import sys, runpy
attempts = []
def check(event, args):
    if event in ('socket.connect', 'socket.getaddrinfo'):
        attempts.append(event)
        raise RuntimeError('Offline test')
sys.addaudithook(check)
runpy.run_path('traces.py', run_name='__main__')
assert not attempts, attempts
"""
    result = subprocess.run([sys.executable, "-c", guard], check=True, capture_output=True,
                            text=True, env={**os.environ, "LANGSMITH_TRACING": "false"})
    assert [row["status"] for row in json.loads(result.stdout)] == ["success", "error"]
