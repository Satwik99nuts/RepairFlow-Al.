"""Run after python main.py --db on the disposable batch dataset."""
import os

import psycopg
from pymongo import MongoClient


def check():
    with psycopg.connect(os.environ["PG_DSN"]) as db:
        day, = db.execute("SELECT max(day) FROM visits").fetchone()
        assert db.execute("SELECT count(*) FROM final_schedule WHERE day=%s", (day,)).fetchone() == (10,)
        assert db.execute("SELECT blocked FROM customers WHERE id=9").fetchone() == (True,)
        assert db.execute("SELECT count(*) FROM call_responses WHERE payload->>'day'=%s",
                          (str(day),)).fetchone() == (10,)
        assert db.execute("SELECT customer FROM waiting_list WHERE day=%s AND promoted",
                          (day,)).fetchall() == [(11,)]
        assert db.execute("SELECT slot,customer FROM final_schedule WHERE day=%s AND tech=%s "
                          "ORDER BY slot", (day, "T1")).fetchall() == [(9, 1), (11, 4), (14, 7), (16, 11)]
        print("PASS T1 schedule, standby promotion and ten daily calls")
        # The outer transaction always rolls back, even if a constraint is missing.
        with db.transaction(force_rollback=True):
            for projection, constraint in [
                ("day,tech,slot,10", "final_schedule_pkey"),
                ("day,'T3',16,1", "final_schedule_day_customer_key"),
            ]:
                try:
                    with db.transaction():
                        db.execute("UPDATE customers SET blocked=true WHERE id=1")
                        db.execute("INSERT INTO final_schedule SELECT " + projection +
                                   " FROM final_schedule WHERE day=%s LIMIT 1", (day,))
                except psycopg.errors.UniqueViolation as error:
                    assert error.diag.constraint_name == constraint
                    assert db.execute("SELECT blocked FROM customers WHERE id=1").fetchone() == (False,)
                    print("PASS", constraint, "duplicate rejected and rollback verified")
                else:
                    raise AssertionError("Double booking accepted")
    with MongoClient(os.environ["MONGO_URI"], serverSelectionTimeoutMS=3000) as client:
        calls = client.repairflow.calls
        assert calls.count_documents({"day": str(day)}) == 11
        assert calls.find_one({"day": str(day), "customer": 11})["position"] == "T1/16"
        handoffs = calls.distinct("customer", {"human": True, "day": str(day)})
        assert sorted(handoffs) == list(range(2, 10))
        assert calls.find_one({"customer": 1, "day": str(day)})["source"] == "inspection"
        print("PASS MongoDB document and eight handoffs")


if __name__ == "__main__":
    check()
