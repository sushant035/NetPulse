# NetPulse Saga Patterns - Presentation Workflow

## Overall Architecture

```mermaid
flowchart LR
    START([Client Request]) --> ORCH[Target Onboarding Saga]
    ORCH --> S1[1. Register Node]
    S1 --> S2[2. Reserve Probe Slot]
    S2 --> S3[3. Enable Alert Rule]
    S3 -->|Success| DONE([COMPLETED])
    S3 -->|Failure| COMP[Compensation]
    COMP --> C3[Disable Alert Rule]
    C3 --> C2[Release Probe Slot]
    C2 --> C1[Deactivate Node]
    C1 --> ROLL([ROLLED BACK])

    C2 -->|Retries exhausted| DLQ[Dead-Letter Queue]
    DLQ --> OPS[Operator Recovery]
    OPS --> RESUME[Resume Compensation]
    RESUME --> ROLL

    OFFLINE[Probe Marked Offline] --> INCIDENT[Incident Service]
    INCIDENT --> NOTICE[Notification Service]
    NOTICE -->|Delivered| OK[Escalation Notified]
    NOTICE -->|Failed| FAIL[Escalation Failed]
    FAIL --> UNDELIVERED[ESCALATION_UNDELIVERED]

    style ORCH fill:#DDEEFF,stroke:#1565C0
    style DONE fill:#C8E6C9,stroke:#1B5E20
    style COMP fill:#FFF3E0,stroke:#EF6C00
    style ROLL fill:#FFCCBC,stroke:#BF360C
    style DLQ fill:#FFCDD2,stroke:#C62828
    style OK fill:#C8E6C9,stroke:#1B5E20
    style FAIL fill:#FFCDD2,stroke:#C62828
```

## Idempotency and Outbox

```mermaid
flowchart LR
    RETRY[Retry Request] --> KEY[Build Saga Idempotency Key]
    KEY --> CHECK{Already Succeeded?}
    CHECK -->|Yes| CACHE[Return Saved Result]
    CHECK -->|No| MUTATE[Run Business Mutation]
    MUTATE --> OUTBOX[Write Outbox Event]
    OUTBOX --> COMMIT[(Atomic Database Commit)]

    style CHECK fill:#FFF3E0,stroke:#EF6C00
    style CACHE fill:#C8E6C9,stroke:#1B5E20
    style COMMIT fill:#F3E5F5,stroke:#7B1FA2
```

## Choreography

```mermaid
sequenceDiagram
    participant P as Probe
    participant I as Incident Service
    participant N as Notification Service

    P->>I: ProbeMarkedOffline
    I->>N: IncidentOpened
    alt Notification succeeds
        N->>I: EscalationNotified
    else Notification fails
        N->>I: EscalationFailed
        I->>I: Mark escalation undelivered
    end
```

## Dead-Letter Recovery

```mermaid
flowchart TD
    FAIL[Compensation Fails] --> R1[Retry 1]
    R1 --> R2[Retry 2]
    R2 --> R3[Retry 3]
    R3 -->|Still fails| DLQ[COMPENSATION_FAILED]
    DLQ --> RECORD[Save Error and Payload]
    RECORD --> EVENT[SagaInterventionRequired]
    EVENT --> OPS[Operator Recovery]
    OPS --> RESUME[Resume Failed Compensation]
    RESUME --> ROLL[ROLLED_BACK]

    style DLQ fill:#FFCDD2,stroke:#C62828
    style OPS fill:#DDEEFF,stroke:#1565C0
    style ROLL fill:#C8E6C9,stroke:#1B5E20
```
