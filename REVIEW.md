# Explain RepairFlow AI in 20 minutes

Start with the tradeoff. “A customer who stays silent might still expect a visit. The system protects their slot and asks staff to resolve it. Only a cancellation or completed move creates a vacancy.” Disclose that Codex generated the implementation and checks. Describe only the experiments you personally performed.

## Minutes 0–3 · Run the desk

Run python main.py. Read a line from left to right. C06 is the customer, T3/11 means technician 3 at 11 IST, hold is the action and the remaining words give the reason. Ten calls yield eleven log entries because one standby receives a booking without a call. With four starts per technician there are twelve possible positions. Two unused positions do not automatically count as cancellations.

In main.py, SEED uses integer division to change time every three customers and modulo to rotate T1 through T3. DEMO is a list of simulated keypad and text pairs. main parses flags, selects a batch or interactive input, saves JSON before attempting a database write and prints outcomes. interactive asks for details after 1 or 3 only. No microphone or phone is involved.

## Minutes 3–7 · Trace one conversation

Run python main.py --call. Press 3 and enter “फ्रिज खराब, मंदिर के पास, शाम”. This means the fridge is faulty, near the temple, in the evening. Predict T2/16 before looking at the output. Open agent.py.

* Call is a TypedDict describing the shared record. Partial fields are allowed because nodes add them progressively. Details is a Pydantic model that checks runtime field types and constrains the slot. Type hints alone cannot ensure a customer really meant a given time.
* build registers four Python functions as LangGraph nodes and compiles app once. START always reaches calling. It records the menu, raw response, acknowledgement and text. route directs 1 and 3 to details and everything else to decision. The graph merges each node's returned fields into the record.
* parse lowercases via its caller, separates clauses and common connectors, then looks for known appliance symptoms and a landmark. preferred_time normalizes Devanagari digits and requires a single time bucket. Bare numeric slots need a clause boundary or time cue. A model result that conflicts with this checker or invents a problem or landmark is marked unclear. Here the normalized slot is 16. samples.jsonl is a set of examples with expected outputs, never training data. Try two time buckets to see the empty slot fallback.
* retrieve searches three FAQ patterns for a source name and fact. details inserts that context and the untrusted reply in a chat prompt. The pipe operator connects prompt, model and JSON parser. In default mode parse supplies the fake model's answer. The optional Ollama branch asks a real local model. The FAQ reply is copied directly, so the fee cannot drift during generation. This is narrow keyword retrieval with prompt augmentation. There is no vector index or open-ended answer synthesis.
* decision prioritizes hazards, opt-out, changed intent, cancellation, invalid keys, unsupported questions, missing details and capacity checks. An extraction exception carries a failure reason. The conditional lambda ends book/cancel paths and routes holds to handoff. handoff adds a flag and review message. A staff member must act separately. An urgent opt-out retains the suppression flag.
* A valid slot different from the original is treated as permission to move even after key 1. Key 3 with the same slot keeps the reservation. In production ask for explicit confirmation before a move.

## Minutes 7–10 · Draw the board

simulate copies SEED. For each caller remove only that customer's old reservation temporarily. Without this step a returning customer could be blocked by their own booking. Build the available technician/time pairs, old position first. Pass just the free hours to the graph. A successful request takes the first matching pair. A hold restores the old position. A cancellation leaves it out. Record released positions and filter out any already taken before assigning IDs 11 through 14 in order.

Trace the Hindi example. T1/16 belongs to C10. The next free evening technician is T2. C01 moves there and C11 receives T1/09. This is a greedy algorithm. Earlier customers have priority, swaps are not optimized, and the fixed time buckets assume equal durations and interchangeable staff. Travel, skills and later dates need a richer model.

## Minutes 10–14 · Explain storage and failure

Run the README database commands in a fresh demo environment. database.save maps logs by customer and builds Mongo documents with stable IDs for this run. It creates SQL tables, writes customers, waitlist, visits, technicians, assignments and responses in one transaction and queries tomorrow in India time. The SQL reservation key prevents two customers sharing a position. A separate unique constraint prevents a customer occupying two positions that day. A foreign key requires the visit to exist.

Run python check_db.py after the batch database demo. Its check function confirms ten responses, saved suppression, both uniqueness constraints and MongoDB handoffs. It uses nested transactions so an expected failure rolls back the flag update. The enclosing test transaction always rolls back. Reproduce the rollback in the PostgreSQL console on the demo data only. Run statements one at a time. Expect a duplicate key error and false after rollback.

```sql
BEGIN;
UPDATE customers SET blocked=true WHERE id=1;
INSERT INTO final_schedule SELECT day,tech,slot,10 FROM final_schedule LIMIT 1;
ROLLBACK;
SELECT blocked FROM customers WHERE id=1;
```

Mongo upserts happen after commit. Show the sample document and human query in db-results.txt. An upsert replaces the same ID or creates it. An entirely new CLI invocation uses a new ID and the same-day SQL guard will reject that second snapshot. For continuous operation, move from snapshots to versioned updates and read stored opt-outs before starting future calls. The simulated input list does not consult earlier runs. In production recover a failed Mongo write with an SQL outbox and idempotent consumers.

## Minutes 14–17 · Defend the eight tests

Run python -m pytest -v. test_required checks the raw response, reason, review flag, suppression and original reservation for each row below. Each case runs the full batch so the capacity test has real surrounding reservations.

| Customer | Input | Why review is necessary |
|---|---|---|
|02|7|No menu option matches.|
|03|Silence|No evidence of consent or cancellation.|
|04|1 then “Actually, I will not be home”|Later words contradict the key.|
|05|“Come sometime after lunch, maybe”|A vague preference is unsafe to book.|
|06|Move to 09|All three technicians have reservations at 09.|
|07|Burning smell|Hazard requires urgent human attention.|
|08|How much will the repair cost?|An inspection fee cannot answer a total repair quote.|
|09|Do not call me again|Block further calls. Review the visit without dialing.|

test_day checks the known fee, cancellation, replacement and uniqueness. test_move checks the Hindi move and refill. test_samples compares all ten labelled examples to the graph extraction.

## Minutes 17–20 · Show observability and answer questions

Run python traces.py first. run_pair sets the tracing mode and capture records each parent outcome via the SDK end callback. The local client disables batching and points at an unused loopback endpoint as a precaution. Child tracing is disabled locally. test_regressions.py verifies the command needs no sockets and covers connected phrases, ambiguous times, changed dates, mixed questions and FIFO reuse. For actual hosted runs follow README tracing steps with --hosted. In traces.py, attempt wraps one simulated call. The first returns its row. The second intentionally raises ValueError when the agent cannot book. The outer handler accepts only that expected failure and waits for uploads in hosted mode. Explain why the red parent run can contain a successful handoff. Never present local logs as hosted traces.

**Why use LangGraph?** The next operation depends on state. Explicit edges make it possible to inspect which inputs skipped extraction and which reached review.

**Why have a model at all?** Real replies vary. The optional model can interpret paraphrases. The deterministic path gives reproducible tests and does not prove model accuracy. Evaluate held-out bilingual examples before enabling inference.

**Can a wrong quote still slip through?** Pattern matching can miss paraphrases or mixed questions. The system has a tiny vocabulary. Add intent validation, separate mixed questions and escalate low confidence. Validate model fields against the original text.

**Why two databases?** Relational keys protect bookings while nested records make conversation review easy. PostgreSQL JSONB alone could simplify a small deployment by removing the second write.

**What fails under concurrency?** Both callers may see the same availability. SQL rejects conflicting inserts. A production worker must reload and retry or hand off, never announce an uncommitted booking.

**What would you improve first?** Check persistent consent before every dial, add real staff acknowledgements and commit before sending confirmation. Then measure false bookings, missed hazards and unnecessary handoffs separately.

### Where to pause the Windows demo

| Time | What to explain |
|---|---|
| 00:00–01:00 | Explain the graph and compare the English confirmation with the Hindi move. |
| 01:00–01:45 | Walk through eight holds and one cancellation. Why does C11 get a slot? |
| 01:45–02:15 | Read the T1 query and explain each uniqueness constraint and rollback. |
| 02:15–02:45 | Inspect the eight handoffs. Explain how database.replay checks the original snapshot and repeats only the Mongo write. |
| 02:45–03:00 | Open the [two public parent runs](README.md#what-to-inspect). Show the booked T1/09 transcript and explain why key 7 produces a red parent after a handled decline. |

### Personal review checklist

- [ ] Set up the project from scratch. Rehearse the Hindi move, a wrong key, an unknown price and an opt-out.
- [ ] Run tests and both database queries. Explain a duplicate rejection, the queue and why holds stay occupied.
- [ ] Generate and inspect two actual LangSmith traces privately. Verify reviewer access and replace any outdated demo material if the implementation changes.
- [ ] Watch the video, review the sharing scope and check the repository for secrets. Explain AI assistance honestly. Submit personally only after review.
