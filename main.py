"""Each run is a new fictional service day scenario."""
import argparse
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from uuid import uuid4

from agent import app, MENU, ASK, SLOTS

SEED = {i: f"T{1+(i-1)%3}/{SLOTS[(i-1)//3]}" for i in range(1, 11)}
DEMO = [
    ("1", "AC not cooling, near Park, 09, inspection fee?"),
    ("7", ""), ("", ""), ("1", "Actually, I will not be home"),
    ("3", "Come sometime after lunch, maybe"),
    ("3", "Tap leaking, near Gate, 09"),
    ("1", "Burning smell"), ("1", "How much will the repair cost?"),
    ("Do not call me again", ""), ("2", "")
]


def simulate(replies):
    board = SEED.copy()
    logs, freed = [], []
    for i, (key, text) in enumerate(replies, 1):
        old = board.pop(i)
        options = [old] + [f"T{n}/{slot}" for slot in SLOTS for n in range(1, 4)]
        free = [p for p in options if p not in board.values()]
        result = app.invoke(dict(customer=i, key=key, text=text,
                                 available=sorted({p[-2:] for p in free})))
        del result["available"]
        action = result["action"]
        if action == "book":
            slot = result["extracted"]["slot"]
            new = next(p for p in free if p.endswith(slot))
            board[i] = new
            result["reason"] = "Confirmed original slot" if new == old else "Moved to available slot"
            result["transcript"].append("Booked " + new)
        elif action == "hold":
            board[i] = old
        if board.get(i) != old:
            freed.append(old)
        logs.append(result)
    for i, pos in zip(range(11, 15), [p for p in dict.fromkeys(freed) if p not in board.values()]):
        if pos not in board.values():
            board[i] = pos
            logs.append(dict(customer=i, action="fill", reason="Next pre-approved standby"))
    return dict(run=uuid4().hex, day=str((datetime.now(timezone(timedelta(hours=5, minutes=30)))
                                        + timedelta(days=1)).date()), logs=logs, board=board)


def interactive():
    print(MENU)
    key = input("Key or Enter for silence > ").strip()
    text = input(ASK + " > ") if key in ("1", "3") else ""
    return [(key, text)]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--call", action="store_true")
    parser.add_argument("--db", action="store_true")
    args = parser.parse_args()
    run = simulate(interactive() if args.call else DEMO)
    path = Path("output") / (run["run"] + ".json")
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(run, ensure_ascii=False, indent=2), encoding="utf8")
    print("RepairFlow AI  |  IST", run["day"], path)
    if args.call:
        print(json.dumps(run["logs"][0], ensure_ascii=False, indent=2))
    for row in run["logs"]:
        i = row["customer"]
        print(f'C{i:02}  {run["board"].get(i, "-----")}  {row["action"]:6} {row["reason"]}')
    if args.db:
        from database import save
        save(run)


if __name__ == "__main__":
    main()
