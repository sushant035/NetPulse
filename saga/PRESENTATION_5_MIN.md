# NetPulse Saga Patterns - 5 Minute Presentation

Target duration: 5 minutes

## 1. The Problem - 30 seconds

NetPulse runs network jobs that contain several steps. If a later step fails, earlier steps may already have changed the system. A Saga records progress and safely reverses completed work.

## 2. Orchestrated Onboarding - 60 seconds

```mermaid
flowchart LR
    A[Register Node] --> B[Reserve Probe Slot]
    B --> C[Enable Alert Rule]
    C -->|Success| D[COMPLETED]
    C -->|Failure| E[Compensate]
    E --> F[Disable Alert]
    F --> G[Release Probe]
    G --> H[Deactivate Node]
    H --> I[ROLLED_BACK]
```

The onboarding workflow has three ordered steps: register the node, reserve a probe slot, and enable the alert rule. If a step fails, compensation runs in reverse order. The node is marked inactive instead of deleted, so audit history remains available.

## 3. Idempotency and Outbox - 55 seconds

```mermaid
flowchart LR
    CALL[Retry] --> KEY[Saga ID + Step + Direction]
    KEY --> CHECK{Succeeded Before?}
    CHECK -->|Yes| CACHE[Return Saved Result]
    CHECK -->|No| WORK[Run Step]
    WORK --> OUTBOX[Save Outbox Event]
    OUTBOX --> COMMIT[(Commit Together)]
```

Network calls can time out after the server actually succeeds. The deterministic idempotency key prevents duplicate probe allocations and duplicate events. The business change and its event are committed together.

## 4. Choreography - 55 seconds

```mermaid
flowchart LR
    OFFLINE[Probe Offline] --> INCIDENT[Incident Service]
    INCIDENT --> NOTICE[Notification Service]
    NOTICE -->|Success| DONE[Escalation Notified]
    NOTICE -->|Failure| FAIL[Escalation Failed]
    FAIL --> UNDELIVERED[ESCALATION_UNDELIVERED]
```

When a probe goes offline, services communicate with events instead of a central orchestrator. Notification failure creates `EscalationFailed`, allowing the Incident Service to mark the escalation undelivered. Duplicate event IDs are ignored.

## 5. DLQ and Recovery - 55 seconds

A compensation may fail because a database or network dependency is unavailable. NetPulse retries it up to three times with bounded delay. After the final failure, it saves an error record and payload in the dead-letter state and publishes `SagaInterventionRequired`. An operator fixes the dependency and resumes from the failed compensation step.

## 6. Summary - 40 seconds

We implemented:

- Central orchestration and LIFO compensation
- Duplicate-safe step retries
- Transactional outbox events
- Event-driven choreography
- Dead-letter recovery for failed compensation

The main idea is simple: complete small steps, undo completed steps if failure occurs, and make every retry safe.

## Timing

| Section | Target |
|---|---:|
| Problem | 0:30 |
| Onboarding | 1:30 |
| Idempotency/outbox | 2:25 |
| Choreography | 3:20 |
| Recovery | 4:15 |
| Summary | 4:55 |
