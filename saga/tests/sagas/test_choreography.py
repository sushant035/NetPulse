from app.sagas.choreography import (
    EventBus,
    IncidentOpened,
    IncidentService,
    NotificationService,
    ProbeMarkedOffline,
    envelope,
)


def test_notification_failure_compensates_incident_with_shared_correlation():
    bus = EventBus()
    incident_service = IncidentService(bus)
    notification_service = NotificationService(bus)
    notification_service.fail = True

    probe = ProbeMarkedOffline(
        **envelope("corr-123", "root-cause"),
        ip_address="10.0.0.20",
    )
    bus.publish(probe)

    incident_id = next(iter(incident_service.incidents))
    assert incident_service.incidents[incident_id] == "ESCALATION_UNDELIVERED"

    correlations = {event.correlation_id for event in bus.events}
    assert correlations == {"corr-123"}

    incident_opened = next(event for event in bus.events if isinstance(event, IncidentOpened))
    assert incident_opened.causation_id == probe.event_id


def test_duplicate_escalation_failed_is_ignored():
    bus = EventBus()
    incident_service = IncidentService(bus)
    notification_service = NotificationService(bus)
    notification_service.fail = True

    bus.publish(ProbeMarkedOffline(
        **envelope("corr-dup", "root-cause"),
        ip_address="10.0.0.21",
    ))

    failed_events = [event for event in bus.events if event.__class__.__name__ == "EscalationFailed"]
    assert len(failed_events) == 1

    bus.publish(failed_events[0])

    assert len(failed_events) == 1
    incident_id = next(iter(incident_service.incidents))
    assert incident_service.incidents[incident_id] == "ESCALATION_UNDELIVERED"
