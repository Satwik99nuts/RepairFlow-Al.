# RepairFlow AI · integration design

**Solid arrows show the simulation. Dotted arrows describe proposed integrations.**

```mermaid
flowchart TD
    P[Call provider] -. signed event .-> C[Calling]
    S[Seed reservations] --> C
    C -->|1 or 3| X[Details]
    F[FAQ and prices] --> X
    C -->|other| D[Decision]
    X -->|validated fields| D
    D -->|hold| H[Human handoff]
    H -.-> Q[Staff queue]
    H --> B[Keep reservation]
    D -->|book or cancel| A[Move, keep or release]
    A --> W[Fill released slots FIFO]
    B --> W
    W --> J[JSON snapshot]
    J --> SQL[PostgreSQL transaction]
    SQL --> M[MongoDB audit]
    SQL -. approved rows .-> T[Dispatch API]
```

**Proposed API boundary**  
POST /calls checks consent and visit ID before contacting the provider. POST /hooks/call receives event ID, call ID, key, speech transcript or timeout. Verify signature and timestamp, persist once by event ID and acknowledge quickly. GET /schedule?day=YYYY-MM-DD&tech=T1 exposes approved visits. POST /reviews/{id}/resolve requires staff authorization and a fresh capacity check.

**Storage**  
PostgreSQL customers, visits, technicians, waiting_list, call_responses and final_schedule own booking state. MongoDB calls stores transcripts, structured details and reasons under a run/customer ID. Minimize retained text, restrict staff access and apply a retention deadline.

**Failure handling for production**  
Reject replays. Queue timeouts for review. Persist opt-outs before further dialing. Page staff for hazards. Re-read reservations on uniqueness conflicts. Add a transactional SQL outbox for audit and dispatch, retry with backoff and isolate repeated failures. Suppress dispatch of unresolved holds. The demo stops after persistence and prints its review queue.
