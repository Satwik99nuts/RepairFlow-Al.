import json
import os
from pathlib import Path

import psycopg
from pymongo import MongoClient

from main import SEED


def documents(run):
    # JSON object keys become strings when a snapshot is read back.
    board = {int(i): pos for i, pos in run["board"].items()}
    return [dict(row, _id=f'{run["run"]}-{row["customer"]}', day=run["day"],
                 position=board.get(row["customer"])) for row in run["logs"]]


def save(run):
    day, board = run["day"], run["board"]
    rows = {r["customer"]: r for r in run["logs"]}
    docs = documents(run)
    with psycopg.connect(os.environ["PG_DSN"]) as db:
        db.execute(Path("schema.sql").read_text())
        for i in range(1, 15):
            db.execute("INSERT INTO customers VALUES (%s,%s) ON CONFLICT(id) DO UPDATE "
                       "SET blocked=customers.blocked OR excluded.blocked",
                       (i, rows.get(i, {}).get("suppress", False)))
            if i > 10:
                db.execute("INSERT INTO waiting_list VALUES (%s,%s,%s)", (i, day, i in board))
            if i in SEED or i in board:
                db.execute("INSERT INTO visits VALUES (%s,%s,%s,%s)",
                           (i, day, SEED.get(i), rows.get(i, {}).get("action", "pending")))
        for n in range(1, 4):
            db.execute("INSERT INTO technicians VALUES (%s) ON CONFLICT DO NOTHING", (f"T{n}",))
        for i, pos in board.items():
            tech, slot = pos.split("/")
            db.execute("INSERT INTO final_schedule VALUES (%s,%s,%s,%s)", (day, tech, int(slot), i))
        for doc in docs:
            if "key" in doc:
                db.execute("INSERT INTO call_responses VALUES (%s,%s,%s)",
                           (doc["_id"], doc["customer"], json.dumps(doc)))
        schedule = db.execute(Path("tomorrow.sql").read_text()).fetchall()
    print(schedule)
    write_audit(docs)


def write_audit(docs):
    with MongoClient(os.environ["MONGO_URI"], serverSelectionTimeoutMS=3000) as client:
        calls = client.repairflow.calls
        for doc in docs:
            calls.replace_one({"_id": doc["_id"]}, doc, upsert=True)
        print(calls.find_one({"_id": docs[0]["_id"]}))
        print("Human queue", sorted(calls.distinct("customer", {"human": True, "day": docs[0]["day"]})))


def replay(snapshot):
    """Retry only the Mongo write for a trusted local snapshot after SQL commit."""
    run = json.loads(Path(snapshot).read_text(encoding="utf8"))
    docs = documents(run)
    with psycopg.connect(os.environ["PG_DSN"]) as db:
        saved = dict(db.execute(
            "SELECT event,payload FROM call_responses WHERE payload->>'day'=%s",
            (run["day"],)).fetchall())
        if not saved or saved != {d["_id"]: d for d in docs if "key" in d}:
            raise ValueError("Snapshot does not match committed calls")
        positions = {str(i): f"{tech}/{slot:02}" for i, tech, slot in db.execute(
            "SELECT customer,tech,slot FROM final_schedule WHERE day=%s", (run["day"],))}
        if positions != run["board"]:
            raise ValueError("Snapshot does not match committed schedule")
    write_audit(docs)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--replay", required=True, help="Original JSON snapshot for Mongo recovery")
    replay(parser.parse_args().replay)
