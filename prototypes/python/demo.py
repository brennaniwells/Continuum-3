"""Runnable walkthrough of the Continuum kernel boundary.

Run from the repository root:

    python -m prototypes.python.demo

Shows the four checks the runtime performs on model-proposed control data:
request parsing, decision validation, checkpoint validation, and mapping a
decision to a runtime instruction. No model, network, or disk access is used.
"""
from __future__ import annotations

from prototypes.python.continuum_kernel import (
    ControlDecision,
    Mode,
    PerseveranceRequest,
    ProtocolError,
    Status,
    TaskState,
    apply_decision,
    parse_perseverance_request,
    validate_checkpoint,
    validate_decision,
)


def step(title: str) -> None:
    print(f"\n== {title} ==")


def main() -> None:
    step("1. Parse a perseverance request")
    request = parse_perseverance_request({
        "perseverance": {
            "mode": "balanced",
            "steer": "finish the analysis",
            "queue": ["verify sources"],
        }
    })
    print(f"mode={request.mode.value} steer={request.steer!r} queue={list(request.queue)}")

    step("2. Validate a model decision")
    decision = ControlDecision(mode=Mode.BALANCED, status=Status.CONTINUE)
    validate_decision(decision, request)
    print(f"accepted: status={decision.status.value}")
    print(f"runtime instruction: {apply_decision(TaskState('t1', 'research'), decision)}")

    step("3. Reject a decision that violates the mode")
    off = PerseveranceRequest(mode=Mode.OFF)
    try:
        validate_decision(ControlDecision(mode=Mode.OFF, status=Status.CONTINUE), off)
    except ProtocolError as exc:
        print(f"rejected: {exc}")

    step("4. Checkpoint validation")
    previous = TaskState(
        task_id="t1",
        objective="research",
        pending=["verify citation"],
        verified_facts=[{"id": "fact-1", "value": "verified"}],
    )
    lossy = TaskState(task_id="t1", objective="research", version=2)
    try:
        validate_checkpoint(lossy, previous)
    except ProtocolError as exc:
        print(f"rejected lossy checkpoint: {exc}")

    complete = TaskState(
        task_id="t1",
        objective="research",
        completed=["verify citation"],
        verified_facts=[{"id": "fact-1", "value": "verified"}],
        version=2,
    )
    validate_checkpoint(complete, previous)
    print("accepted checkpoint that completes pending work and keeps facts")


if __name__ == "__main__":
    main()
