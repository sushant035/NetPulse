from app.sagas.steps import SagaState, TargetSteps


def test_duplicate_probe_assignment_allocates_one_slot_and_event():
    state = SagaState()
    steps = TargetSteps(state)
    payload = {"ip_address": "10.0.0.8"}

    first = steps.assign_probe_slot("saga-1", payload)
    second = steps.assign_probe_slot("saga-1", payload)

    assert first == second
    assert state.probe_slots["10.0.0.8"] is True
    probe_events = [event for event in state.outbox if event["event_type"] == "ProbeSlotAssigned"]
    assert len(probe_events) == 1


def test_duplicate_release_is_no_op_and_does_not_repeat_event():
    state = SagaState()
    steps = TargetSteps(state)
    payload = {"ip_address": "10.0.0.9"}

    first = steps.release_probe_slot("saga-2", payload)
    second = steps.release_probe_slot("saga-2", payload)

    assert first == second
    no_op_events = [event for event in state.outbox if event["event_type"] == "NO_OP_COMPENSATED"]
    assert len(no_op_events) == 1
