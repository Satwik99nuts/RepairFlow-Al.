"""Capture local summaries or explicitly upload mock runs with --hosted."""
import os
from langsmith import Client, traceable, tracing_context
from langchain_core.tracers.langchain import wait_for_all_tracers
from main import simulate, DEMO


@traceable(name="RepairFlow booking attempt")
def attempt(reply, hosted=False):
    with tracing_context(enabled=hosted):
        row = simulate([reply])["logs"][0]
    if row.get("human"):
        raise ValueError("Booking declined: " + row["reason"])
    return row


def run_pair(hosted=False):
    import json

    if hosted and (os.getenv("LANGSMITH_TRACING") != "true" or not os.getenv("LANGSMITH_API_KEY")):
        raise SystemExit("Set LangSmith tracing and key locally first.")
    summaries = []

    def capture(run):
        summaries.append(dict(name=run.name, status="error" if run.error else "success",
                              result=run.error.strip().splitlines()[-1] if run.error
                              else run.outputs.get("reason", "booked")))

    client = None if hosted else Client(api_url="http://127.0.0.1:1", auto_batch_tracing=False)
    with tracing_context(enabled=True if hosted else "local", client=client):
        for reply in DEMO[:2]:
            try:
                attempt(reply, hosted=hosted, langsmith_extra={"on_end": capture})
            except ValueError as error:
                if str(error) != "Booking declined: Invalid key":
                    raise
    if hosted:
        wait_for_all_tracers()
    if [s["status"] for s in summaries] != ["success", "error"]:
        raise RuntimeError("Expected one successful booking and one declined booking")
    print(json.dumps(summaries, indent=2))


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--hosted", action="store_true", help="Upload mock runs to LangSmith")
    run_pair(parser.parse_args().hosted)
