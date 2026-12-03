import types

import pytest

from app.sagas.orchestrator import SagaStepError, TargetOnboardingSaga


PAYLOAD = {"hostname": "edge-01", "ip_address": "192.168.10.1"}


def test_happy_path():
    saga = TargetOnboardingSaga()
    result = saga.start(PAYLOAD)

    assert result.status == "COMPLETED"
    assert saga.state.nodes[PAYLOAD["ip_address"]] == "PROVISIONING"
    assert saga.state.probe_slots[PAYLOAD["ip_address"]] is True
    assert saga.state.alert_rules[PAYLOAD["ip_address"]] is True


def test_step_3_failure_rolls_back_in_lifo_order():
    saga = TargetOnboardingSaga()

    def fail_alert(_saga_id, _payload):
        raise SagaStepError("alert service unavailable")

    saga.steps.enable_alert_rule = fail_alert
    result = saga.start(PAYLOAD)

    assert result.status == "ROLLED_BACK"
    assert saga.state.probe_slots[PAYLOAD["ip_address"]] is False
    assert saga.state.nodes[PAYLOAD["ip_address"]] == "DEPROVISIONED"


def test_transient_compensation_failure_succeeds_on_third_attempt():
    saga = TargetOnboardingSaga(sleep=lambda _delay: None)
    original = saga.steps.release_probe_slot
    attempts = 0

    def flaky(saga_id, payload):
        nonlocal attempts
        attempts += 1
        if attempts < 3:
            raise SagaStepError("DB deadlock")
        return original(saga_id, payload)

    saga.steps.release_probe_slot = flaky

    def fail_alert(_saga_id, _payload):
        raise SagaStepError("alert service unavailable")

    saga.steps.enable_alert_rule = fail_alert
    result = saga.start(PAYLOAD)

    assert attempts == 3
    assert result.status == "ROLLED_BACK"


def test_persistent_compensation_failure_enters_dlq_and_resumes():
    saga = TargetOnboardingSaga(sleep=lambda _delay: None)

    def fail_release(_saga_id, _payload):
        raise SagaStepError("dependency unreachable")

    saga.steps.release_probe_slot = fail_release

    def fail_alert(_saga_id, _payload):
        raise SagaStepError("alert service unavailable")

    saga.steps.enable_alert_rule = fail_alert
    result = saga.start(PAYLOAD)

    assert result.status == "COMPENSATION_FAILED"
    assert result.saga_id in saga.dead_letters
    assert result.saga_id in saga.executions

    saga.steps.release_probe_slot = types.MethodType(
        lambda _self, saga_id, payload: saga.steps._release_slot(payload["ip_address"]),
        saga.steps,
    )
    resumed = saga.resume_failed_compensation(result.saga_id)

    assert resumed.status == "ROLLED_BACK"
    assert result.saga_id not in saga.dead_letters
