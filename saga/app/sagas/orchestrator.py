import random
import traceback
import time
from dataclasses import dataclass, field
from typing import Any, Callable
from uuid import uuid4

from .steps import SagaStepError, SagaState, TargetSteps


@dataclass
class SagaExecution:
    saga_id: str
    correlation_id: str
    workflow_type: str
    payload: dict[str, Any]
    status: str = "PENDING"
    current_step_index: int = -1
    error_reason: str | None = None
    completed_steps: list[str] = field(default_factory=list)
    failed_step_index: int | None = None


class TargetOnboardingSaga:
    def __init__(self, state: SagaState | None = None, max_attempts: int = 3,
                 backoff_base: float = 0.01, sleep: Callable[[float], None] = time.sleep):
        self.state = state or SagaState()
        self.steps = TargetSteps(self.state)
        self.executions: dict[str, SagaExecution] = {}
        self.dead_letters: dict[str, dict[str, Any]] = {}
        self.max_attempts = max_attempts
        self.backoff_base = backoff_base
        self.sleep = sleep

    def start(self, payload: dict[str, Any], correlation_id: str | None = None) -> SagaExecution:
        saga_id = str(uuid4())
        execution = SagaExecution(
            saga_id=saga_id,
            correlation_id=correlation_id or str(uuid4()),
            workflow_type="TargetOnboarding",
            payload=payload,
        )
        self.executions[saga_id] = execution
        execution.status = "RUNNING"

        forward_steps = [
            ("register_node", self.steps.register_node),
            ("assign_probe_slot", self.steps.assign_probe_slot),
            ("enable_alert_rule", self.steps.enable_alert_rule),
        ]

        for index, (step_name, handler) in enumerate(forward_steps):
            execution.current_step_index = index
            try:
                handler(saga_id, payload)
                execution.completed_steps.append(step_name)
            except SagaStepError as exc:
                execution.error_reason = str(exc)
                self._compensate(execution)
                break

        if execution.status not in {"ROLLED_BACK", "COMPENSATION_FAILED"}:
            execution.status = "COMPLETED"
        return execution

    def _compensate(self, execution: SagaExecution) -> None:
        execution.status = "COMPENSATING"
        compensation_steps = {
            "enable_alert_rule": ("disable_alert_rule", self.steps.disable_alert_rule),
            "assign_probe_slot": ("release_probe_slot", self.steps.release_probe_slot),
            "register_node": ("deactivate_node", self.steps.deactivate_node),
        }

        for index in range(len(execution.completed_steps) - 1, -1, -1):
            forward_name = execution.completed_steps[index]
            compensation_name, handler = compensation_steps[forward_name]
            try:
                self._retry_compensation(execution, handler, compensation_name)
            except Exception as exc:
                execution.status = "COMPENSATION_FAILED"
                execution.failed_step_index = index
                execution.error_reason = str(exc)
                self.dead_letters[execution.saga_id] = {
                    "saga_id": execution.saga_id,
                    "failed_step_index": index,
                    "exception_stack_trace": traceback.format_exc(),
                    "payload": execution.payload,
                    "remaining_compensations": execution.completed_steps[:index + 1],
                }
                self.state.outbox.append({
                    "event_type": "SagaInterventionRequired",
                    "saga_id": execution.saga_id,
                    "failed_step": compensation_name,
                })
                return
        execution.status = "ROLLED_BACK"

    def _retry_compensation(self, execution: SagaExecution,
                            handler: Callable[[str, dict[str, Any]], dict[str, Any]],
                            compensation_name: str) -> dict[str, Any]:
        last_error: Exception | None = None
        for attempt in range(1, self.max_attempts + 1):
            try:
                return handler(execution.saga_id, execution.payload)
            except Exception as exc:
                last_error = exc
                if attempt == self.max_attempts:
                    break
                delay = self.backoff_base * (2 ** (attempt - 1)) * (0.5 + random.random())
                self.sleep(delay)
        raise last_error or RuntimeError(f"{compensation_name} failed")

    def resume_failed_compensation(self, saga_id: str) -> SagaExecution:
        execution = self.executions[saga_id]
        dead_letter = self.dead_letters.get(saga_id)
        if execution.status != "COMPENSATION_FAILED" or dead_letter is None:
            return execution

        execution.status = "COMPENSATING"
        failed_index = dead_letter["failed_step_index"]
        compensation_steps = {
            "enable_alert_rule": ("disable_alert_rule", self.steps.disable_alert_rule),
            "assign_probe_slot": ("release_probe_slot", self.steps.release_probe_slot),
            "register_node": ("deactivate_node", self.steps.deactivate_node),
        }

        for index in range(failed_index, -1, -1):
            forward_name = execution.completed_steps[index]
            _, handler = compensation_steps[forward_name]
            try:
                self._retry_compensation(execution, handler, forward_name)
            except Exception as exc:
                execution.status = "COMPENSATION_FAILED"
                execution.error_reason = str(exc)
                return execution

        execution.status = "ROLLED_BACK"
        execution.error_reason = None
        execution.failed_step_index = None
        self.dead_letters.pop(saga_id, None)
        return execution
