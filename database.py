import json
import os
from pathlib import Path

import psycopg
from pymongo import MongoClient

from main import SEED


def save(run):
    day, board = run["day"], run["board"]
    rows = {r["customer"]: r for r in run["logs"]}
    docs = [dict(r, _id=run["run"] + "-" + str(i), day=day,
                 position=board.get(i)) for i, r in rows.items()]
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
        print(db.execute(Path("tomorrow.sql").read_text()).fetchall())
    with MongoClient(os.environ["MONGO_URI"], serverSelectionTimeoutMS=3000) as client:
        calls = client.repairflow.calls
        for doc in docs:
            calls.replace_one({"_id": doc["_id"]}, doc, upsert=True)
        print(calls.find_one({"_id": docs[0]["_id"]}))
        print("Human queue", calls.distinct("customer", {"human": True, "day": day}))
