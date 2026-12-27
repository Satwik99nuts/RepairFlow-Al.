import json
from pathlib import Path

import pytest

from main import simulate, DEMO, SEED


@pytest.mark.parametrize("customer,reason", [
    (2, "Invalid key"), (3, "No answer"),
    (4, "Availability uncertain or changed"), (5, "Availability uncertain or changed"),
    (6, "Requested slot full"), (7, "Urgent hazard"),
    (8, "I don't know that answer"), (9, "Contact blocked, review visit without calling")
])
def test_required(customer, reason):
    run = simulate(DEMO)
    row = run["logs"][customer-1]
    assert row["reason"] == reason and row["human"]
    assert row["suppress"] == (customer == 9)
    assert run["board"][customer] == SEED[customer]
    assert (row["key"], row["text"]) == DEMO[customer-1]


def test_day():
    run = simulate(DEMO)
    assert "Inspection costs INR 250." in run["logs"][0]["transcript"]
    assert 10 not in run["board"] and run["board"][11] == SEED[10]
    assert len(set(run["board"].values())) == len(run["board"]) == 10


def test_move():
    run = simulate([("3", "फ्रिज खराब, मंदिर के पास, शाम")])
    assert run["board"][1] == "T2/16" and run["board"][11] == "T1/09"


def test_samples():
    lines = Path("samples.jsonl").read_text(encoding="utf8").splitlines()
    assert len(lines) == 10
    for line in lines:
        pair = json.loads(line)
        assert simulate([("1", pair["reply"])])["logs"][0]["extracted"] == pair["expected"]
