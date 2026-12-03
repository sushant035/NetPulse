# NetPulse Saga Patterns - Implementation Document

Date: 2026-12-03

## Overview

This document records the work completed for the NetPulse Saga Patterns lab. The implementation is located at the repository root under `saga/`.

Feature branch:

```text
feature/saga-workflows
```

## Project Workflow Chart

```mermaid
flowchart TD
    A[Start target onboarding] --> B[TargetOnboardingSaga]
    B --> C[Persist saga execution and set RUNNING]
    C --> D[Step 1: register_node]
    D --> E[Atomic idempotency guard and forward mutation]
    E --> F[Step 2: assign_probe_slot]
    F --> G[Atomic idempotency guard and outbox event]
    G --> H[Step 3: enable_alert_rule]

    H -->|Success| I[Set COMPLETED]
    H -->|SagaStepError| J[Set COMPENSATING]

    J --> K[Disable alert rule]
    K --> L[Release probe slot]
    L --> M[Deactivate node semantically]
    M -->|All compensations succeed| N[Set ROLLED_BACK]

    K -->|Transient failure| O[Exponential backoff retry]
    O -->|Attempt 3 succeeds| L
    O -->|Max attempts exhausted| P[Set COMPENSATION_FAILED]
    P --> Q[Write SagaDeadLetter]
    Q --> R[Emit SagaInterventionRequired]
    R --> S[Operator recovery service]
    S --> T[resume_failed_compensation]
    T -->|Recovered| N

    U[ProbeMarkedOffline] --> V[IncidentService]
    V --> W[Create incident and publish IncidentOpened]
    W --> X[NotificationService]
    X -->|Success| Y[Publish EscalationNotified]
    X -->|Failure| Z[Publish EscalationFailed]
    Z --> AA[IncidentService compensation]
    AA --> AB[Set ESCALATION_UNDELIVERED]

    Z -. duplicate event_id .-> AC[Event bus deduplicates delivery]
```

## Package Structure

```text
saga/
├── README.md
├── IMPLEMENTATION_DOCUMENT.md
├── requirements.txt
├── app/
│   ├── __init__.py
│   └── sagas/
│       ├── __init__.py
│       ├── choreography.py
│       ├── database.py
│       ├── models.py
│       ├── orchestrator.py
│       └── steps.py
└── tests/
    └── sagas/
        ├── __init__.py
        ├── test_choreography.py
        ├── test_database_models.py
        ├── test_idempotency.py
        └── test_onboarding_saga.py
```

## Lab 01 - Orchestrated Provisioning Saga

Implemented a centralized `TargetOnboardingSaga` that executes the following forward steps:

1. `register_node` sets the target to `PROVISIONING`.
2. `assign_probe_slot` reserves a polling worker slot.
3. `enable_alert_rule` enables the offline alert rule.

Forward steps maintain isolated in-memory state for testing and append completed step names to an execution stack.

If a forward step raises `SagaStepError`, the orchestrator compensates completed steps in LIFO order:

1. `disable_alert_rule`
2. `release_probe_slot`
3. `deactivate_node`

The compensation for `deactivate_node` uses semantic deactivation with status `DEPROVISIONED`, preserving audit history instead of deleting the node.

## Lab 02 - Idempotent Retries and Transactional Outbox

Implemented deterministic idempotency keys using:

```text
{saga_id}:{step_name}:{direction}
```

Examples:

```text
saga-1:assign_probe_slot:FORWARD
saga-1:release_probe_slot:COMPENSATE
```

The idempotency registry and outbox event list use the same local step execution state. When a key already succeeded, the cached result is returned without repeating the mutation or creating another outbox event.

Duplicate compensation calls that find no active state return a no-op result and record `NO_OP_COMPENSATED`.

## Lab 03 - Event-Driven Choreography Saga

Implemented Pydantic event envelopes and an in-process event bus.

Event types:

- `ProbeMarkedOffline`
- `IncidentOpened`
- `EscalationNotified`
- `EscalationFailed`

Every event envelope includes:

- `event_id`
- `correlation_id`
- `causation_id`
- `timestamp`

Implemented services:

- `IncidentService` opens incidents and performs escalation compensation.
- `NotificationService` dispatches notifications and emits `EscalationFailed` on failure.

The event bus suppresses duplicate deliveries using event IDs. Downstream events preserve the triggering event's correlation ID and use the parent event ID as their causation ID.

## Lab 04 - Dead-Letter Recovery

Implemented bounded compensation retries with exponential backoff:

- Maximum of 3 attempts
- Bounded exponential delay
- Random jitter multiplier

If compensation remains unsuccessful:

- Saga status changes to `COMPENSATION_FAILED`
- A dead-letter record stores the failed step index, exception stack trace, and payload
- A `SagaInterventionRequired` outbox event is emitted
- `resume_failed_compensation(saga_id)` re-runs remaining compensations from the failed step

## SQLAlchemy Models

Implemented in `app/sagas/models.py`:

- `SagaExecution` - persistent workflow execution state
- `SagaStepLog` - forward and compensation step logs
- `IdempotencyRecord` - deterministic idempotency registry
- `OutboxEvent` - transactional outbox records
- `SagaDeadLetter` - failed compensation recovery records

Implemented SQLite-compatible database setup in `app/sagas/database.py`.

## Test Coverage

The test suite covers:

- Happy-path onboarding completion
- Step 3 rollback and LIFO compensation
- Transient compensation failure followed by retry success
- Persistent compensation failure, DLQ entry, and operator recovery
- Duplicate probe-slot allocation suppression
- Exactly-one outbox event for duplicate delivery
- No-op compensation for an unexecuted step
- SQLAlchemy table creation
- Choreography notification failure compensation
- Shared correlation IDs
- Duplicate `EscalationFailed` delivery suppression

## Verification

Run the complete Saga suite from the NetPulse repository root:

```bash
cd /home/suspodda615/NetPulse
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=saga microservices/.venv/bin/pytest saga/tests/sagas -v
```

Final verification result:

```text
9 passed in 0.36s
```

Python diagnostics found no source errors.

## Current Repository Location

The Saga package was moved from `microservices/saga/` to the repository root:

```text
/home/suspodda615/NetPulse/saga
```

Current feature branch:

```text
feature/saga-workflows
```

## Scope and Integration Status

Completed as a standalone Saga lab package. It provides executable orchestration, compensation, idempotency, choreography, dead-letter recovery, SQLAlchemy model definitions, and tests.

The package is not yet integrated into the existing NetPulse FastAPI routes or Alembic migrations. That would be a separate integration step for application startup, dependency injection, route exposure, database migration, and production event publishing.