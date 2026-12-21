import unittest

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


class ContinuumKernelTests(unittest.TestCase):
    def test_parse_existing_request_shape(self):
        request = parse_perseverance_request({
            "perseverance": {
                "mode": "balanced",
                "steer": "finish the analysis",
                "queue": ["verify sources"],
            }
        })
        self.assertEqual(request.mode, Mode.BALANCED)
        self.assertEqual(request.queue, ("verify sources",))

    def test_reject_invalid_mode(self):
        with self.assertRaises(ProtocolError):
            parse_perseverance_request({"perseverance": {"mode": "turbo"}})

    def test_reject_non_string_queue(self):
        with self.assertRaises(ProtocolError):
            parse_perseverance_request({"perseverance": {"queue": [1]}})

    def test_off_mode_rejects_continue(self):
        request = PerseveranceRequest(mode=Mode.OFF)
        decision = ControlDecision(mode=Mode.OFF, status=Status.CONTINUE)
        with self.assertRaises(ProtocolError):
            validate_decision(decision, request)

    def test_dream_maps_to_checkpoint_instruction(self):
        state = TaskState(task_id="t1", objective="research")
        decision = ControlDecision(mode=Mode.BALANCED, status=Status.DREAM)
        self.assertEqual(apply_decision(state, decision), "prepare_checkpoint")

    def test_checkpoint_cannot_drop_pending_work(self):
        previous = TaskState(
            task_id="t1", objective="research", pending=["verify citation"]
        )
        candidate = TaskState(
            task_id="t1", objective="research", pending=[], version=2
        )
        with self.assertRaises(ProtocolError):
            validate_checkpoint(candidate, previous)

    def test_checkpoint_preserves_verified_fact_ids(self):
        previous = TaskState(
            task_id="t1",
            objective="research",
            verified_facts=[{"id": "fact-1", "value": "verified"}],
        )
        candidate = TaskState(task_id="t1", objective="research", version=2)
        with self.assertRaises(ProtocolError):
            validate_checkpoint(candidate, previous)


if __name__ == "__main__":
    unittest.main()
