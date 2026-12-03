from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, ConfigDict


class EventEnvelope(BaseModel):
    model_config = ConfigDict(extra="forbid")

    event_id: str
    correlation_id: str
    causation_id: str
    timestamp: datetime


class ProbeMarkedOffline(EventEnvelope):
    ip_address: str


class IncidentOpened(EventEnvelope):
    incident_id: str
    ip_address: str


class EscalationNotified(EventEnvelope):
    incident_id: str


class EscalationFailed(EventEnvelope):
    incident_id: str
    reason: str


class EventBus:
    def __init__(self):
        self._subscribers: dict[type, list[Any]] = {}
        self._delivered_event_ids: set[str] = set()
        self.events: list[BaseModel] = []

    def subscribe(self, event_type: type, handler: Any) -> None:
        self._subscribers.setdefault(event_type, []).append(handler)

    def publish(self, event: BaseModel) -> None:
        event_id = getattr(event, "event_id", None)
        if event_id in self._delivered_event_ids:
            return
        self._delivered_event_ids.add(event_id)
        self.events.append(event)
        for handler in self._subscribers.get(type(event), []):
            handler(event)


def envelope(correlation_id: str, causation_id: str) -> dict[str, Any]:
    return {
        "event_id": str(uuid4()),
        "correlation_id": correlation_id,
        "causation_id": causation_id,
        "timestamp": datetime.now(timezone.utc),
    }


class IncidentService:
    def __init__(self, bus: EventBus):
        self.bus = bus
        self.incidents: dict[str, str] = {}
        bus.subscribe(ProbeMarkedOffline, self.on_probe_offline)
        bus.subscribe(EscalationFailed, self.on_escalation_failed)

    def on_probe_offline(self, event: ProbeMarkedOffline) -> None:
        incident_id = f"INC-{event.event_id[:8]}"
        self.incidents[incident_id] = "OPEN"
        self.bus.publish(IncidentOpened(
            **envelope(event.correlation_id, event.event_id),
            incident_id=incident_id,
            ip_address=event.ip_address,
        ))

    def on_escalation_failed(self, event: EscalationFailed) -> None:
        if event.incident_id in self.incidents:
            self.incidents[event.incident_id] = "ESCALATION_UNDELIVERED"


class NotificationService:
    def __init__(self, bus: EventBus):
        self.bus = bus
        self.fail = False
        bus.subscribe(IncidentOpened, self.on_incident_opened)

    def on_incident_opened(self, event: IncidentOpened) -> None:
        if self.fail:
            self.bus.publish(EscalationFailed(
                **envelope(event.correlation_id, event.event_id),
                incident_id=event.incident_id,
                reason="Webhook unavailable",
            ))
            return
        self.bus.publish(EscalationNotified(
            **envelope(event.correlation_id, event.event_id),
            incident_id=event.incident_id,
        ))
