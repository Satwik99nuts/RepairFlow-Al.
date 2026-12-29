# RepairFlow AI

RepairFlow is a Python command-line simulation for an appliance repair team planning tomorrow’s visits. Customers can confirm, cancel or move a visit in Hindi or English. The program assigns technician slots, fills cancellations from a waiting list and flags cases that need a person’s judgment.

**[Watch the three-minute demo](demo-windows.mp4)** · [Flow diagram and integration design](DESIGN.md) · [Successful booking](https://aws.smith.langchain.com/public/c9d777d4-9bfe-4665-8a72-6d3f16fa2208/r/01a2c0ef-4bdb-73e7-9b55-cdbf361089a2?start_time=2026-12-29T08%3A33%3A57.723281Z) · [Intentional failure](https://aws.smith.langchain.com/public/487a73e4-499b-4b05-9ae9-02f2b6ae3922/r/01a2c0ef-4c87-7d1d-9b71-b81e365f663a?start_time=2026-12-29T08%3A33%3A57.89549Z)

The default demo runs locally with synthetic data. You need Python 3.12 and the packages listed below. You can try the full workflow without a phone service, database, API key or model download. The program simulates keypad choices and speech transcripts using typed text.

## Run your first service day

If you already have the project, open a terminal in the folder that contains `main.py`. Otherwise, clone it first. The repository name ends in a period, so the clone URL has **two dots** before `git`. Naming the local folder `repairflow` keeps the path simple on Windows.

```sh
git clone https://github.com/Satwik99nuts/RepairFlow-Al..git repairflow
cd repairflow
```

Use a fresh terminal with `LOCAL_MODEL`, `LANGSMITH_TRACING` and `LANGCHAIN_TRACING_V2` unset. This keeps the demo in mock mode with hosted tracing off.

**Windows PowerShell**

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
$env:PYTHONUTF8 = "1"
```

If PowerShell blocks activation, skip that line and use `.\.venv\Scripts\python.exe` in place of `python` in the following commands.

**macOS or Linux**

```sh
python3.12 -m venv .venv
source .venv/bin/activate
```

**On either platform**, install the dependencies once and run the sample day.

```sh
python -m pip install -r requirements.txt
python main.py
```

The program prints a schedule and writes a new `output/<run-id>.json` file. Each run starts with the same ten reservations for tomorrow in India Standard Time (IST). The date and run ID change. [Open a complete example](example-windows.json).

```text
C01  T1/09  book    Confirmed original slot
C02  T2/09  hold    Invalid key
C10  -----  cancel  Customer pressed 2
C11  T1/16  fill    Next pre-approved standby
```

Read `C01  T1/09` as “customer 1 with technician 1 at 09:00 IST.” The four rows above illustrate all possible outcomes.

| Outcome | What happens to the slot |
| --- | --- |
| `book` | The customer keeps their original slot or takes an available one. |
| `hold` | The original slot stays reserved for staff review. Do not dispatch the technician yet. |
| `cancel` | The reservation is released. |
| `fill` | The next pre-approved standby takes a released slot that remains free. |

The sample day ends with **one confirmation, eight holds and one cancellation**. C11 takes C10’s T1/16 slot. That extra assignment explains why ten calls produce eleven log entries.

## Try a conversation

```sh
python main.py --call
```

This replaces C01’s call and leaves the other nine reservations in place. Type one choice at the first prompt. For `1` or `3`, enter the second line when prompted. Use invented details only.

| First input | Second input | Expected result |
| --- | --- | --- |
| `1` | `AC not cooling, near Park, 09, inspection fee?` | Keep T1/09 and return the INR 250 inspection fee. |
| `3` | `फ्रिज खराब, मंदिर के पास, शाम` | Move to T2/16 and give C11 the released T1/09 slot. |
| `2` | No second prompt | Cancel C01 and offer T1/09 to C11. |
| `7` or Enter for silence | No second prompt | Hold the original reservation for review. |
| `Do not call me again` | No second prompt | Flag the opt-out and keep the visit for staff review. |

Run the command again to try another example. For the most reliable extraction, separate the appliance problem, landmark and preferred time with commas. Supported starts are `09`, `11`, `14` and `16`. An address like “near gate 09” alone does not select a time.

## How a booking decision works

1. **Record the response.** [agent.py](agent.py) builds a LangGraph workflow. The calling node records the menu and raw input. Keys 1 and 3 go to detail extraction. Other inputs go directly to the decision node.
2. **Extract details and answer questions.** A small bilingual FAQ matches inspection fees, working hours and filter cleaning prices. LangChain passes the retrieved fact and reply through a prompt, model and Pydantic parser. Known answers are copied verbatim. Unsupported questions go to review.
3. **Decide and hand off.** The decision node checks for hazards, opt-outs, changed availability, incomplete details and capacity. A hold routes to the handoff node, which records the reason and flags the call for staff.
4. **Update the board.** [main.py](main.py) temporarily frees the caller’s current position so they can keep it. Three technicians have four starts each. The scheduler prefers the original position, then the first available match. After all calls, it assigns released positions to C11–C14 in waiting-list order.
5. **Save the result.** The JSON snapshot contains `day`, `run`, `board` and `logs`. The board maps customer IDs to positions. The logs explain decisions and include transcripts and extracted fields when available.

The default `FakeListLLM` returns JSON generated by parsing rules. This exercises the LangChain workflow and booking policy. It does not measure live-model accuracy. [DESIGN.md](DESIGN.md) separates the implemented simulation from proposed telephony, webhook and dispatch integrations.

## Verify the results

```sh
python -m pytest -q
python traces.py
```

The Windows run passed **46 tests**. [Test results and database evidence](windows-results.txt) · [Ten labelled Hindi and English examples](samples.jsonl) · [Local trace summaries](local-traces.json)

| Sample customer | Scenario | Expected handling |
| --- | --- | --- |
| C02 | Presses 7 | Invalid key |
| C03 | No response | No answer |
| C04 | Confirms, then says they will be away | Changed availability |
| C05 | Requests “sometime after lunch, maybe” | Uncertain time |
| C06 | Requests a full 09:00 slot | Keep the original booking |
| C07 | Reports a burning smell | Urgent human review |
| C08 | Asks for the total repair price | Escalate the unknown quote |
| C09 | Asks to stop calls | Flag suppression and review without calling |

All eight cases keep their original reservations. [Flow tests](test_flow.py) check these cases and the labelled examples. [Regression tests](test_regressions.py) cover ambiguous times, mixed questions, waiting-list reuse and offline tracing.

`python traces.py` produces one success and one intentional error locally. For key 7, the graph safely requests human review. The wrapper in [traces.py](traces.py) raises `Booking declined: Invalid key` to make the declined booking visible as a failed parent run. The public links at the top show the two hosted outcomes without requiring a sign-in.

## Optional database demo

Use this section to inspect persistent bookings and transcripts. The basic simulation above already works without these services.

- **PostgreSQL** stores customers, visits, technicians, the waiting list, call responses and the final schedule in one transaction. [schema.sql](schema.sql) prevents two bookings for the same technician, day and slot, and prevents one customer from occupying two positions on the same day.
- **MongoDB** stores each conversation as a document with its transcript, extracted JSON, decision and review reason. [database.py](database.py) uses the run and customer IDs to make repeated audit writes safe.

Use fresh disposable databases on an isolated development machine with Docker Compose. [compose.yaml](compose.yaml) binds both services to loopback. MongoDB has no authentication in this demo. Keep the same terminal open for all commands.

**PowerShell**

```powershell
$env:RF_PASSWORD = [guid]::NewGuid().ToString("N")
$env:PG_DSN = "postgresql://postgres:$($env:RF_PASSWORD)@127.0.0.1:55432/repairflow"
$env:MONGO_URI = "mongodb://127.0.0.1:27027"
```

**Bash**

```sh
export RF_PASSWORD=$(python -c 'import secrets; print(secrets.token_hex(16))')
export PG_DSN="postgresql://postgres:$RF_PASSWORD@127.0.0.1:55432/repairflow"
export MONGO_URI=mongodb://127.0.0.1:27027
```

Start the services and check readiness. Wait for PostgreSQL to accept connections and MongoDB to return `ok: 1`.

```sh
docker compose up -d
docker compose exec -T postgres pg_isready -U postgres -d repairflow
docker compose exec -T mongo mongosh --quiet --eval "db.runCommand({ping:1})"
```

Run the batch **once per fresh demo day**. [check_db.py](check_db.py) expects the full sample batch.

```sh
python main.py --db
python check_db.py
docker compose exec -T postgres psql -U postgres repairflow -c "SELECT * FROM final_schedule ORDER BY tech,slot"
docker compose exec -T mongo mongosh repairflow --quiet --eval "db.calls.find({human:true},{customer:1,reason:1}).toArray()"
```

Expect ten scheduled positions, eleven MongoDB documents and eight human handoffs. [tomorrow.sql](tomorrow.sql) lists tomorrow’s visits by technician in IST. [Sample query output](db-results.txt) is available without Docker. Use `docker compose down` when finished with the disposable containers.

**If MongoDB fails after PostgreSQL commits**, restore connectivity and use the original trusted JSON snapshot. Replace `RUN_ID` with the ID printed by the failed run.

```sh
python database.py --replay output/RUN_ID.json
```

Replay compares the saved calls and board with PostgreSQL before repeating MongoDB upserts. Keep the snapshot because it contains the standby events. Starting a new `--db` run for the same day will conflict with the committed schedule.

## Optional hosted tracing

The published examples are sufficient for viewing the traces. To upload a new pair, use an authorized LangSmith workspace and synthetic data only. Hosted tracing can include transcripts. Keep `LOCAL_MODEL` unset and use a private terminal with the virtual environment activated.

For the AWS workspace, set `$env:LANGSMITH_ENDPOINT="https://aws.api.smith.langchain.com"` in PowerShell or `export LANGSMITH_ENDPOINT=https://aws.api.smith.langchain.com` in Bash. For other regions, use the endpoint assigned to your workspace.

Enter your key only at the hidden prompt. The command passes it to the child process without putting it in command history.

```sh
python -c "import getpass,os,subprocess,sys,warnings; warnings.simplefilter('error',getpass.GetPassWarning); env=dict(os.environ,LANGSMITH_TRACING='true',LANGSMITH_PROJECT='repairflow-demo',LANGSMITH_API_KEY=getpass.getpass('LangSmith key: ')); sys.exit(subprocess.call([sys.executable,'traces.py','--hosted'],env=env))"
```

Check the two newest `RepairFlow booking attempt` parent runs in `repairflow-demo`. Look for `Booked T1/09` and `Booking declined: Invalid key`. Local output alone cannot confirm an upload.

## Limitations and development notes

- The scheduler assumes equal visit lengths, interchangeable technicians and pre-approved standby customers. A different valid time can move a booking even after key 1. A production system should confirm moves explicitly.
- Pattern matching can miss paraphrases, hazards and negations. The simulation records opt-outs but does not read earlier snapshots before future calls. Real deployment requires persistent consent checks and an active staff queue.
- Windows database checks used standalone PostgreSQL 18.6 and MongoDB 7.0.26. The Docker Compose setup and optional Ollama integration were not verified. The Ollama path requires `langchain-ollama`, a locally running model that supports JSON and `LOCAL_MODEL` set to its model tag.
- **AI assistance.** OpenAI Codex helped implement the application, write tests and documentation, run checks and produce the captioned demo. All examples use synthetic customer data.
