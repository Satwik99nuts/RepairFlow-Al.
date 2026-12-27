"""Run only with explicit opt-in and a configured LangSmith project."""
import os
from langsmith import traceable
from langchain_core.tracers.langchain import wait_for_all_tracers
from main import simulate, DEMO


@traceable(name="RepairFlow booking attempt")
def attempt(reply):
    row = simulate([reply])["logs"][0]
    if row.get("human"):
        raise ValueError("Booking declined: " + row["reason"])
    return row


if __name__ == "__main__":
    if os.getenv("LANGSMITH_TRACING") != "true" or not os.getenv("LANGSMITH_API_KEY"):
        raise SystemExit("Set LangSmith tracing and key locally first.")
    print(attempt(DEMO[0]))
    try:
        attempt(DEMO[1])
    except ValueError as error:
        print(error)
    wait_for_all_tracers()
