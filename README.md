# RepairFlow AI

A text simulation for tomorrow’s appliance visits. All customers are invented IDs. No telephone service, real messages, paid models or API keys are needed for the default demo. AI assistance disclosure: OpenAI Codex implemented the code, wrote tests and documentation, ran the cloud checks and generated the captioned demo. The candidate must review and explain it before submission.

## What to inspect

Start with the [Windows audit and submission checklist](AUDIT.md) and [three-minute captioned demo](demo-windows.mp4). The Windows rerun used synthetic data on 28 December 2026. The original Linux artifacts remain available for comparison.

| Requirement | Entry point | Evidence |
|---|---|---|
| Keypad, details, FAQ, human review | python main.py --call | [Full mock day](example-windows.json) |
| Schedule and FIFO backfill | python main.py | [Flow and integration design](DESIGN.md) |
| Eight edge cases and bilingual extraction | python -m pytest -v | [46 Windows checks](windows-results.txt) and [10 samples](samples.jsonl) |
| Reservations and audit trail | python main.py --db then python check_db.py | [Windows queries and recovery](windows-results.txt) |
| Local trace summaries | python traces.py | [Success and error](local-traces.json) |
| Hosted LangSmith traces | AWS · repairflow-demo | [Confirmed T1/09](https://aws.smith.langchain.com/public/c9d777d4-9bfe-4665-8a72-6d3f16fa2208/r/01a2c0ef-4bdb-73e7-9b55-cdbf361089a2?start_time=2026-12-29T08%3A33%3A57.723281Z) · [Intentional invalid-key error](https://aws.smith.langchain.com/public/487a73e4-499b-4b05-9ae9-02f2b6ae3922/r/01a2c0ef-4c87-7d1d-9b71-b81e365f663a?start_time=2026-12-29T08%3A33%3A57.89549Z) |

## Run from this directory

Use Python 3.12. In Windows PowerShell run these commands. If activation is restricted, use .\.venv\Scripts\python.exe wherever the subsequent examples use python.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
$env:PYTHONUTF8="1"
```

Linux or cloud shell

```sh
python3.12 -m venv .venv
source .venv/bin/activate
```

Then on either system, with LOCAL_MODEL and LANGSMITH_TRACING unset

```sh
python -m pip install -r requirements.txt
python main.py
python main.py --call
python -m pytest -v
python traces.py
```

The batch deliberately concentrates eight exceptional calls in one day. See example-windows.json for the complete output. Interactive mode replaces only customer 1's call and leaves nine pending reservations. Press Enter for silence or type a key or opt-out. For 1 or 3 enter one line such as “AC leaking, near park, 09” or “फ्रिज खराब, मंदिर के पास, शाम”. Try “AC leaking near park at 16” or “फ्रिज खराब है मंदिर के पास शाम”. Comma-separated clauses and explicit 09, 11, 14 or 16 are most reliable. A bare address number such as “near gate 09” is insufficient to choose a time. The rule set covers common phrases only. Use mock details exclusively. Each invocation creates an independent snapshot in output/. Times are IST. A hold reserves capacity but must never be dispatched automatically. Standbys are assumed pre-approved for any released slot.

## Database demo

Optional Docker Compose on an isolated development machine. Use fresh disposable databases. Set RF_PASSWORD to a new URL-safe disposable value locally before starting. Keep the unauthenticated MongoDB port local. In Bash use

```sh
export RF_PASSWORD=$(python -c 'import secrets;print(secrets.token_hex(16))')
docker compose up -d
export PG_DSN="postgresql://postgres:$RF_PASSWORD@127.0.0.1:55432/repairflow"
export MONGO_URI=mongodb://127.0.0.1:27027
```

Or in PowerShell

```powershell
$env:RF_PASSWORD=[guid]::NewGuid().ToString("N")
docker compose up -d
$env:PG_DSN="postgresql://postgres:$($env:RF_PASSWORD)@127.0.0.1:55432/repairflow"
$env:MONGO_URI="mongodb://127.0.0.1:27027"
```

Wait for both servers, then run once per fresh demo day

```sh
python main.py --db
python check_db.py
docker compose exec -T postgres psql -U postgres repairflow -c "SELECT * FROM final_schedule ORDER BY tech,slot"
docker compose exec -T mongo mongosh repairflow --quiet --eval "db.calls.find({human:true},{customer:1,reason:1}).toArray()"
```

The CLI executes schema.sql and tomorrow.sql, prints the board ordered by technician, reads one Mongo document and lists handoffs. See db-results.txt. A second same-day snapshot conflicts deliberately. Use docker compose down only when ready to discard these disposable containers. The sample uses no named volumes.

PostgreSQL enforces the reservation and customer uniqueness rules even when writers race. A connection context commits all SQL changes together or rolls them back. MongoDB keeps variable-length transcripts and nested extraction and decision fields together for review. SQL also keeps call payloads for recovery. The two databases do not share an atomic transaction. An audit failure requires replay of the saved documents with the same run/customer IDs. There is no automatic retry worker.

If SQL committed and MongoDB failed, restore MongoDB connectivity and use the original trusted snapshot path printed by the failed run. Replace RUN_ID in `python database.py --replay output/RUN_ID.json`. This compares the call payloads and board with SQL before repeating Mongo upserts. Keep the snapshot intact because standby logs exist only in the snapshot until MongoDB succeeds. Repeating `main.py --db` creates a different run and conflicts with the existing day.

## Trace privacy

The default python traces.py captures two parent summaries locally via the LangSmith SDK. A regression test blocks socket connections and DNS during this command. Keep LOCAL_MODEL and global tracing variables unset for the offline demo. Hosted mode enables child spans, including mock transcripts. Configure tracing only in the shell used for that run.

## Optional runs

* Local inference: install langchain-ollama separately, run Ollama locally with a previously downloaded JSON-capable model and set LOCAL_MODEL to its local tag. The prompt and parser stay the same. The default FakeListLLM returns rule-generated JSON. This tests wiring and policy, not general language intelligence. Retrieval matches a short bilingual FAQ by pattern and injects the fact into the extraction prompt. The response copies the retrieved sentence verbatim to avoid invented prices.
* Windows verification used Python 3.12.10, PostgreSQL 18.6 and MongoDB 7.0.26. Original Linux results are in tests.txt and db-results.txt. Docker Compose and Ollama remain unverified.

## Capture the two hosted traces

Reviewers can open both public links [above](#what-to-inspect) without an API key. Both runs used synthetic inputs and FakeListLLM. The steps below are optional for reproducing the upload.

1. Start a fresh terminal in this directory and activate the virtual environment. Leave LOCAL_MODEL unset. Run `python traces.py` first. Expect one success and one invalid-key error. These are local summaries only. For this AWS workspace, set `$env:LANGSMITH_ENDPOINT="https://aws.api.smith.langchain.com"` in PowerShell before the hosted run.
2. Use an authorized [LangSmith workspace](https://smith.langchain.com/) with available free quota. In **Settings → API Keys**, create a personal access token with the intended default workspace, if permitted. Follow [LangSmith’s key instructions](https://docs.langchain.com/langsmith/create-account-api-key). Stop if billing, a new account or additional permission is required.
3. In a private interactive terminal, run the command below. It starts `python traces.py --hosted` in a child process with the required environment. Enter the key only at the hidden prompt. Never paste it into chat, the command itself, Git or a recording. Use your workspace’s configured endpoint if outside the default region.

```sh
python -c "import getpass,os,subprocess,sys,warnings; warnings.simplefilter('error',getpass.GetPassWarning); env=dict(os.environ,LANGSMITH_TRACING='true',LANGSMITH_PROJECT='repairflow-demo',LANGSMITH_API_KEY=getpass.getpass('LangSmith key: ')); sys.exit(subprocess.call([sys.executable,'traces.py','--hosted'],env=env))"
```

4. In **repairflow-demo**, find the latest two **RepairFlow booking attempt** parent runs. Check timestamps and expand the graph steps. The success should show customer 1 keeping T1/09. The failed wrapper should show **Booking declined: Invalid key** after the graph handles key 7. The wrapper deliberately reports the declined booking as an error.
5. Copy each parent run’s URL into private submission notes. Check that the intended reviewer can open both. A local summary or a zero exit code alone cannot confirm upload. If the runs are missing, check the workspace, region and upload warnings before retrying. Revoke any disposable key after verification.

Read [the one-page design](DESIGN.md) and [the review guide](REVIEW.md). The separate silent three-minute video uses captured outputs. Keep credentials, real data and original correspondence out of Git.
