# RepairFlow AI submission audit

28 December 2026 · Windows · synthetic service day 29 December IST

**Pending submission.** The Windows demo and database checks passed. The two hosted parent URLs are missing. On 29 December the supplied GitHub repository was connected and its main branch matched the reported baseline commit `eafd48165b8a5bc8ce7bb6fa497567a667e7650a`. No telephone call, hosted tracing or recruiter submission was made.

OpenAI Codex assisted with the original implementation and this review, code changes, tests, documentation and captioned demo. The candidate should explain the design and distinguish personal checks from automated checks.

## Requirement checklist

| Requirement | Result | Evidence and scope |
|---|---|---|
| 1. Menu and response log | PASS | [calling and route](agent.py), [interactive and batch](main.py), [test_required](test_flow.py). Silence and invalid input retain the original key and a transcript. |
| 2. Hindi and English structured details | PASS | [Details, preferred_time, parse, details](agent.py), [ten labelled examples](samples.jsonl), test_samples and both [CLI runs](windows-results.txt). Limited to the supported phrasing. |
| 3. Schedule, holds and standby order | PASS | [simulate and SEED](main.py), decision and handoff in agent.py, [reuse and exhaustion tests](test_regressions.py). A hold consumes capacity. IDs 11–14 encode standby order. |
| 4. Graph, LangChain and FAQ | PASS | [Call and build](agent.py) wire three agents plus review. retrieve selects a curated fact, the prompt includes it, FakeListLLM returns deterministic JSON, Pydantic checks structure and policy screens the result. Known fees are copied. Mixed or unknown questions detected by the rules go to review. |
| 5. SQL and MongoDB | PASS | [Six tables and constraints](schema.sql), [ordered query](tomorrow.sql), [save and replay](database.py), [T1, rollback and Mongo checks](check_db.py), [document and results](windows-results.txt). |
| 6. Eight required cases | PASS | [DEMO](main.py) and [test_required](test_flow.py) exercise the full day. The [snapshot](example-windows.json) contains inputs, reasons, transcripts and assignments. |
| 7. Examples and design | PASS | [Ten JSONL examples](samples.jsonl) and [one-page design](DESIGN.md) cover flow, proposed APIs, webhook, tables and failures. No training. |
| 8. Submission package | PARTIAL | [Setup](README.md), [review guide](REVIEW.md), [Windows results](windows-results.txt) and [180-second captioned demo](demo-windows.mp4) are local. The two hosted links are outstanding. |
| 8a. Hosted success and error | FAIL | No authorized upload or verified URLs. [traces.py](traces.py) ran offline only. The second parent deliberately raises after a handled invalid key. |

## What changed

The baseline passed 24 tests but booked complete requests containing “09 or 17”, “09:00 pm”, “not tomorrow”, “never call me again” or “inspection fee and motor replacement price?”. A simulated key 2 with smoke produced an urgent hold while the transcript said the visit was cancelled.

* **agent.py** rejects ambiguous alternatives and unsupported clock readings, normalizes exact AM/PM times, recognizes more opt-outs and changed availability, and checks for unanswered questions before returning a fee. Key 2 acknowledges the request first. Only a cancellation decision announces cancellation.
* **database.py** adds manual replay after a SQL commit. Reusing the original IDs prevents duplicate audit documents. It converts JSON board keys back to integers and verifies committed calls and positions. Use trusted, intact local files only. The SQL call table omits standby events.
* **check_db.py** scopes the response count to the demo day and checks T1, the promotion and all eleven Mongo documents. It assumes the latest day is the supplied batch. Run only on a disposable dataset.
* **test_regressions.py** adds 22 cases. The original FIFO and SQL constraints worked. The scheduler and schema were retained.

## Reproduced on Windows

The local .venv used Python 3.12.10 and uv to install the pinned requirements. pip check found no broken requirements. The final rerun passed 46 tests in 4.73 seconds. [Detailed output](windows-results.txt) contains the earlier verbose 46-test pass, CLI captures, local traces, normal database run, SQL results and recovery experiment. Machine-specific project paths were shortened.

| Customer | Input | Outcome |
|---|---|---|
| C02 | 7 | Invalid key |
| C03 | Silence | No answer |
| C04 | 1 then “Actually, I will not be home” | Changed availability |
| C05 | “Come sometime after lunch, maybe” | Uncertain time |
| C06 | Move to 09 | Full |
| C07 | Burning smell | Urgent review |
| C08 | Total repair cost | Unknown quote |
| C09 | Do not call me again | Suppression and review without calling |

All eight kept their original reservations. C01 confirmed, C10 cancelled and C11 took T1/16. The two other free starts were never released by callers. A separate Hindi call moved C01 to T2/16 and gave C11 T1/09.

Standalone PostgreSQL 18.6 and MongoDB 7.0.26 ran on isolated loopback ports with fresh storage. The existing PostgreSQL service was left alone. Both uniqueness violations rolled back a flag update. In a separate run an unreachable Mongo endpoint produced ServerSelectionTimeoutError after SQL committed. Two replays restored exactly eleven documents. A different snapshot failed validation and a second same-day SQL insert failed with UniqueViolation. The eight handoffs remained intact. Disposable servers were stopped.

## Boundaries and final steps

* The greedy board assumes equal durations, interchangeable technicians and pre-approved standbys. Key 1 plus a different valid time permits a move. Require explicit confirmation before changing a real visit. The simulation records suppression but does not consult earlier snapshots before calls.
* Pattern matching can miss paraphrases, hazards, negations or unusual questions. Pydantic validates shape, not intent. An optional local Ollama branch exists. Keep it on loopback, pin a reviewed model and integration version in a separate environment, disable tracing, use synthetic held-out Hindi and English replies and compare missed hazards and false bookings before adoption. No live model or Docker run was verified.
* Follow the [private capture procedure](README.md#capture-the-two-hosted-traces) only after workspace authorization. Enter the key at the hidden terminal prompt. Verify the two distinct parent runs by project, time, synthetic input, child steps and outcome. Copy only their dashboard URLs into private notes. Check reviewer access under the intended sharing policy, then revoke any disposable token. No local file substitutes for either URL.
* Watch the demo, rehearse [the 20-minute review](REVIEW.md), compare these files with the intended Git checkout, review the diff and exclude local environments, credentials and output. Publish only after approval. Verify the submitted revision and both links before the 29 December 2026, 6:02 PM IST deadline.
