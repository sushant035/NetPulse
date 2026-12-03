# NetPulse Saga Project Workflow

## End-to-End Workflow

```mermaid
flowchart TD
    START([Start]) --> ORCHESTRATOR[TargetOnboardingSaga]

    subgraph Orchestrated Workflow
        ORCHESTRATOR --> REGISTER[Register node as PROVISIONING]
        REGISTER --> PROBE[Allocate probe slot]
        PROBE --> ALERT[Enable alert rule]
        ALERT --> COMPLETE[COMPLETED]

        ALERT -->|Step failure| COMPENSATING[COMPENSATING]
        COMPENSATING --> C1[Disable alert rule]
        C1 --> C2[Release probe slot]
        C2 --> C3[Deactivate node to DEPROVISIONED]
        C3 --> ROLLBACK[ROLLED_BACK]
    end

    subgraph Idempotency and Outbox
        REGISTER --> GUARD[Check saga_id + step_name + direction]
        PROBE --> GUARD
        ALERT --> GUARD
        GUARD -->|New key| MUTATE[Mutate business state]
        MUTATE --> COMMIT[Commit state and outbox atomically]
        GUARD -->|SUCCEEDED| CACHE[Return cached result]
        COMMIT --> EVENT[Publish domain event]
    end

    subgraph Dead-Letter Recovery
        C1 -->|Failure| RETRY[Bounded exponential backoff]
        RETRY -->|Attempts remain| C1
        RETRY -->|3 attempts exhausted| DLQ[COMPENSATION_FAILED]
        DLQ --> DEADLETTER[Persist SagaDeadLetter]
        DEADLETTER --> INTERVENTION[Emit SagaInterventionRequired]
        INTERVENTION --> OPERATOR[Operator invokes recovery]
        OPERATOR --> RESUME[resume_failed_compensation]
        RESUME --> ROLLBACK
    end

    subgraph Choreographed Alert Escalation
        OFFLINE[ProbeMarkedOffline] --> INCIDENT[IncidentService opens ticket]
        INCIDENT --> OPENED[IncidentOpened]
        OPENED --> NOTIFICATION[NotificationService]
        NOTIFICATION -->|Success| NOTIFIED[EscalationNotified]
        NOTIFICATION -->|Failure| FAILED[EscalationFailed]
        FAILED --> COMPENSATE[Mark escalation undelivered]
        FAILED -. Duplicate event ID .-> IGNORE[Ignore duplicate delivery]
    end

    COMPLETE --> OFFLINE
```

## Correlation and Causation Flow

```mermaid
sequenceDiagram
    participant P as Probe
    participant I as IncidentService
    participant N as NotificationService

    P->>I: ProbeMarkedOffline<br/>correlation_id=C<br/>causation_id=root
    I->>N: IncidentOpened<br/>correlation_id=C<br/>causation_id=Probe.event_id
    alt Notification succeeds
        N->>I: EscalationNotified<br/>correlation_id=C<br/>causation_id=Incident.event_id
    else Notification fails
        N->>I: EscalationFailed<br/>correlation_id=C<br/>causation_id=Incident.event_id
        I->>I: Compensation<br/>ESCALATION_UNDELIVERED
    end
```

## State Transitions

### Orchestrated Saga

```text
PENDING -> RUNNING -> COMPLETED
                 |
                 +-> COMPENSATING -> ROLLED_BACK
                                  |
                                  +-> COMPENSATION_FAILED
                                         |
                                         +-> ROLLED_BACK after recovery
```

### Choreography Incident

```text
OPEN -> ESCALATION_UNDELIVERED
```
