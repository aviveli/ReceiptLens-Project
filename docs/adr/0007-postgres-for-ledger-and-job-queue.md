# ADR-0007: Use Postgres for the event-sourced ledger and the job queue

- **Status:** Accepted
- **Date:** 2026-12-23
- **Milestone:** M1 correction (feedback F4)

## Context

The course requires an event-sourced, auditable ledger. Corrections are events, and every posting can be reversed. The [design](../../openspec/changes/m1-receipt-ledger-requirements/design.md) (section 7) uses an append-only `ledger_events` table with the event types `posted`, `reversed`, and `category_confirmed`. Balances and category reports come from projections that the system can rebuild from the events.

The pipeline also needs a job queue: upload → object store → job queue → extraction worker. The API and the worker write at the same time. A worker can stop during processing. Processing again must never create a second posting. The [domain model](../domain-model.md) requires append-only events (INV-L1), at most one active posting for each receipt (INV-L5), and totals that the system can compute again from the events (INV-L6).

The expected scale is small: a few thousand receipts at most, with one or a few workers.

Options considered for storage:

1. **Postgres with an append-only event table and projections that the system can rebuild.**
2. **SQLite:** one file and no server. Concurrent writes from the API and the worker are weaker, and it is not a good fit for the planned Docker Compose setup.
3. **Dedicated event store (for example Kurrent):** designed for events, but it adds a service and operating work with no benefit at this scale.

Options considered for the job queue:

1. **Postgres table:** workers claim jobs with `SELECT … FOR UPDATE SKIP LOCKED`.
2. **Redis (or another message broker):** a common queue pattern, but it adds a service. A job update and its ledger event cannot commit in one transaction.

## Decision

We use **Postgres for both**:

1. `ledger_events` is append-only. The application never updates or deletes a ledger event. A correction is a new `reversed` event followed by a new `posted` event.
2. Balances and category reports are projections. The system can rebuild them from `ledger_events` at any time.
3. Receipts, review state, categorization tables, and jobs are ordinary tables in the same database.
4. A worker claims a job with `SELECT … FOR UPDATE SKIP LOCKED` and sets a lease time. If the worker stops, the lease expires and the job returns to the queue. The job counts processing attempts and stops at the configured maximum (draft value: 3), then routes the receipt to review with `extraction_failed`.
5. The worker writes the decision, the ledger event, and the job completion in one transaction. A unique constraint allows at most one active posting for each receipt. Processing a job again therefore cannot create a second posting.
6. Postgres runs as a service in Docker Compose.

The agent proposed Postgres for both storage and the queue, and the team accepted it.

## Consequences

- **Positive:** The ledger is auditable. Every change is a stored event, and the system can rebuild projections to check them.
- **Positive:** One transaction covers the job, the decision, and the ledger event. This makes the "at most one posting" rule a database guarantee, not only application logic.
- **Positive:** The system has one fewer service to run, monitor, and test.
- **Negative:** The system needs a database server, also for local development and CI.
- **Negative:** A Postgres queue has lower throughput than a dedicated broker. This is acceptable at the expected scale.
- **Negative:** The application must prevent updates and deletes on `ledger_events`. Database permissions or a trigger can enforce this.

## Revisit when

- Queue load causes lock contention or slows ledger queries, for example in the M4 run on 1,000 receipts.
- The project needs many workers on different machines or event streaming to other services.

Then consider a dedicated broker for the queue first, and record the change in a new ADR.
