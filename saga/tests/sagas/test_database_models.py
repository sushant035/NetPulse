from sqlalchemy import create_engine

from app.sagas.models import Base, IdempotencyRecord, OutboxEvent, SagaDeadLetter, SagaExecution, SagaStepLog


def test_saga_tables_create_in_sqlite():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    table_names = set(Base.metadata.tables)
    assert "saga_executions" in table_names
    assert "saga_step_logs" in table_names
    assert "saga_idempotency" in table_names
    assert "transactional_outbox" in table_names
    assert "saga_dead_letters" in table_names
