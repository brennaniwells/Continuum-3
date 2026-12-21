"""Minimal reference kernel for Continuum 3 Native.

This is an interface prototype, not a production runtime or model implementation.
It demonstrates the boundary between model-proposed control decisions and
runtime-validated state transitions. It performs no external tool execution.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Mapping
import json


class Mode(str, Enum):
    OFF = "off"
    BALANCED = "balanced"
    UNLIMITED = "unlimited"


class Status(str, Enum):
    CONTINUE = "continue"
    DONE = "done"
    DREAM = "dream"


@dataclass(frozen=True)
class PerseveranceRequest:
    mode: Mode = Mode.BALANCED
    steer: str | None = None
    queue: tuple[str, ...] = ()


@dataclass(frozen=True)
class ControlDecision:
    mode: Mode
    status: Status
    reason: str | None = None


@dataclass
class TaskState:
    task_id: str
    objective: str
    constraints: list[str] = field(default_factory=list)
    completed: list[str] = field(default_factory=list)
    pending: list[str] = field(default_factory=list)
    verified_facts: list[dict[str, Any]] = field(default_factory=list)
    assumptions: list[str] = field(default_factory=list)
    unresolved: list[str] = field(default_factory=list)
    teammate_status: dict[str, str] = field(default_factory=dict)
    version: int = 1

    def to_json(self) -> str:
        return json.dumps(self.__dict__, sort_keys=True, separators=(",", ":"))


class ProtocolError(ValueError):
    """Raised when model-proposed protocol data is invalid."""


def parse_perseverance_request(raw: Mapping[str, Any]) -> PerseveranceRequest:
    """Parse the existing request shape with strict type and enum validation."""
    if not isinstance(raw, Mapping):
        raise ProtocolError("request must be an object")
    payload = raw.get("perseverance", {})
    if not isinstance(payload, Mapping):
        raise ProtocolError("perseverance must be an object")

    try:
        mode = Mode(payload.get("mode", Mode.BALANCED.value))
    except (ValueError, TypeError) as exc:
        raise ProtocolError("unsupported perseverance mode") from exc

    steer = payload.get("steer")
    if steer is not None and not isinstance(steer, str):
        raise ProtocolError("steer must be a string or null")

    queue = payload.get("queue", [])
    if not isinstance(queue, list) or not all(isinstance(item, str) for item in queue):
        raise ProtocolError("queue must be a list of strings")

    return PerseveranceRequest(mode=mode, steer=steer, queue=tuple(queue))


def validate_decision(decision: ControlDecision, request: PerseveranceRequest) -> None:
    """Validate a model decision before the runtime acts on it."""
    if not isinstance(decision, ControlDecision):
        raise ProtocolError("decision must be a ControlDecision")
    if request.mode is Mode.OFF and decision.status is not Status.DONE:
        raise ProtocolError("perseverance is off; continuation and Dreaming are disabled")
    if decision.status is Status.DREAM and request.mode is Mode.OFF:
        raise ProtocolError("Dreaming is disabled")


def validate_checkpoint(candidate: TaskState, previous: TaskState) -> None:
    """Reject checkpoints that silently change identity or drop critical state."""
    if candidate.task_id != previous.task_id:
        raise ProtocolError("checkpoint task_id mismatch")
    if candidate.objective != previous.objective:
        raise ProtocolError("checkpoint objective mismatch")
    if candidate.version <= previous.version:
        raise ProtocolError("checkpoint version must increase")

    missing_pending = set(previous.pending) - set(candidate.pending) - set(candidate.completed)
    if missing_pending:
        raise ProtocolError(
            "checkpoint dropped pending work without completing it: "
            + ", ".join(sorted(missing_pending))
        )

    old_fact_ids = {
        fact.get("id") for fact in previous.verified_facts if fact.get("id") is not None
    }
    new_fact_ids = {
        fact.get("id") for fact in candidate.verified_facts if fact.get("id") is not None
    }
    if not old_fact_ids.issubset(new_fact_ids):
        raise ProtocolError("checkpoint dropped previously verified facts")


def apply_decision(state: TaskState, decision: ControlDecision) -> str:
    """Return a runtime instruction; does not execute tools or schedule agents."""
    if decision.status is Status.CONTINUE:
        return "continue_inference"
    if decision.status is Status.DREAM:
        return "prepare_checkpoint"
    return "mark_task_complete"
