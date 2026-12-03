# NetPulse Saga Patterns Lab

Implementation of all four Saga pattern labs in `app/sagas/`.

## Run tests

```bash
cd /home/suspodda615/NetPulse
PYTHONPATH=saga microservices/.venv/bin/pytest saga/tests/sagas -v
```

## Documentation

- [Implementation document](IMPLEMENTATION_DOCUMENT.md)
- [Workflow charts](WORKFLOW.md)
- [Presentation workflow](PRESENTATION_WORKFLOW.md)
- [Five-minute presentation](PRESENTATION_5_MIN.md)

## Features

- Central orchestration with LIFO compensation
- Deterministic idempotency and transactional outbox records
- Event-envelope choreography with correlation and deduplication
- Bounded compensation retries and dead-letter recovery
