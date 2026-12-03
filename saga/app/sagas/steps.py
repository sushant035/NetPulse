from dataclasses import dataclass, field
from typing import Any, Callable


class SagaStepError(RuntimeError):
    pass


@dataclass
class SagaState:
    nodes: dict[str, str] = field(default_factory=dict)
    probe_slots: dict[str, bool] = field(default_factory=dict)
    alert_rules: dict[str, bool] = field(default_factory=dict)
    idempotency: dict[str, dict[str, Any]] = field(default_factory=dict)
    outbox: list[dict[str, Any]] = field(default_factory=list)


class IdempotentOutboxStore:
    def __init__(self, state: SagaState):
        self.state = state

    def run(self, saga_id: str, step_name: str, direction: str, event_type: str,
            mutation: Callable[[], dict[str, Any]]) -> dict[str, Any]:
        key = f"{saga_id}:{step_name}:{direction}"
        existing = self.state.idempotency.get(key)
        if existing and existing["status"] == "SUCCEEDED":
            return existing["result"]

        result = mutation()
        self.state.idempotency[key] = {"status": "SUCCEEDED", "result": result}
        self.state.outbox.append({
            "event_type": event_type,
            "saga_id": saga_id,
            "step_name": step_name,
            "direction": direction,
            "payload": result,
        })
        return result


class TargetSteps:
    def __init__(self, state: SagaState):
        self.state = state
        self.store = IdempotentOutboxStore(state)

    def register_node(self, saga_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        target_ip = payload["ip_address"]
        return self.store.run(saga_id, "register_node", "FORWARD", "NodeProvisioning",
            lambda: self._set_node(target_ip, "PROVISIONING"))

    def assign_probe_slot(self, saga_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        target_ip = payload["ip_address"]
        return self.store.run(saga_id, "assign_probe_slot", "FORWARD", "ProbeSlotAssigned",
            lambda: self._assign_slot(target_ip))

    def enable_alert_rule(self, saga_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        target_ip = payload["ip_address"]
        return self.store.run(saga_id, "enable_alert_rule", "FORWARD", "AlertRuleEnabled",
            lambda: self._enable_alert(target_ip))

    def deactivate_node(self, saga_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        target_ip = payload["ip_address"]
        return self.store.run(saga_id, "deactivate_node", "COMPENSATE", "NodeDeactivated",
            lambda: self._set_node(target_ip, "DEPROVISIONED"))

    def release_probe_slot(self, saga_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        target_ip = payload["ip_address"]
        if not self.state.probe_slots.get(target_ip):
            return self.store.run(saga_id, "release_probe_slot", "COMPENSATE",
                "NO_OP_COMPENSATED", lambda: {"ip_address": target_ip, "status": "NO_OP"})
        return self.store.run(saga_id, "release_probe_slot", "COMPENSATE", "ProbeSlotReleased",
            lambda: self._release_slot(target_ip))

    def disable_alert_rule(self, saga_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        target_ip = payload["ip_address"]
        if not self.state.alert_rules.get(target_ip):
            return self.store.run(saga_id, "disable_alert_rule", "COMPENSATE",
                "NO_OP_COMPENSATED", lambda: {"ip_address": target_ip, "status": "NO_OP"})
        return self.store.run(saga_id, "disable_alert_rule", "COMPENSATE", "AlertRuleDisabled",
            lambda: self._disable_alert(target_ip))

    def _set_node(self, target_ip: str, status: str) -> dict[str, Any]:
        self.state.nodes[target_ip] = status
        return {"ip_address": target_ip, "status": status}

    def _assign_slot(self, target_ip: str) -> dict[str, Any]:
        self.state.probe_slots[target_ip] = True
        return {"ip_address": target_ip, "reserved": True}

    def _release_slot(self, target_ip: str) -> dict[str, Any]:
        self.state.probe_slots[target_ip] = False
        return {"ip_address": target_ip, "released": True}

    def _enable_alert(self, target_ip: str) -> dict[str, Any]:
        self.state.alert_rules[target_ip] = True
        return {"ip_address": target_ip, "enabled": True}

    def _disable_alert(self, target_ip: str) -> dict[str, Any]:
        self.state.alert_rules[target_ip] = False
        return {"ip_address": target_ip, "enabled": False}
