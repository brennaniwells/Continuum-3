"""Tests for the archived Continuum-1 checkpoint scaffold.

The archive directory name contains a hyphen, so it is loaded as the package
``continuum1_reference`` straight from its path.
"""
import importlib.util
import json
import random
import sys
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

ARCHIVE = Path(__file__).resolve().parents[1] / "archive" / "continuum1-reference"


def _load_package():
    name = "continuum1_reference"
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(
        name, ARCHIVE / "__init__.py", submodule_search_locations=[str(ARCHIVE)]
    )
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


_load_package()
from continuum1_reference.handoff import CheckpointError, CheckpointStore  # noqa: E402
from continuum1_reference.state import ContinuumTaskState, validate_transition  # noqa: E402


def _state(**overrides):
    base = dict(task_id="task-1", objective="research the topic")
    base.update(overrides)
    return ContinuumTaskState(**base)


class StateTests(unittest.TestCase):
    def test_large_recurrent_state_is_not_limited_by_json_cap(self):
        rng = random.Random(0)
        state = _state(recurrent_state=[rng.uniform(-1, 1) for _ in range(4096)])
        payload = state.to_dict()  # previously raised: 4096 floats as JSON exceed 64 KiB
        self.assertIsNone(payload["recurrent_state"])

    def test_transition_rejects_dropped_pending_work(self):
        prev = _state(pending=["verify citation"], revision=1)
        cand = _state(pending=[], revision=2)
        with self.assertRaises(ValueError):
            validate_transition(prev, cand)

    def test_transition_allows_completing_pending_work(self):
        prev = _state(pending=["verify citation"], revision=1)
        cand = _state(completed=["verify citation"], revision=2)
        validate_transition(prev, cand)

    def test_transition_rejects_non_increasing_revision(self):
        prev = _state(revision=3)
        with self.assertRaises(ValueError):
            validate_transition(prev, _state(revision=3))

    def test_transition_rejects_removed_discoveries(self):
        prev = _state(discoveries=["source A is primary"], revision=1)
        with self.assertRaises(ValueError):
            validate_transition(prev, _state(revision=2))

    def test_transition_rejects_objective_change(self):
        with self.assertRaises(ValueError):
            validate_transition(_state(revision=1), _state(objective="other", revision=2))


class CheckpointStoreTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.store = CheckpointStore(self.root)

    def tearDown(self):
        self._tmp.cleanup()

    def test_round_trip_with_large_recurrent_state(self):
        rng = random.Random(1)
        values = [rng.uniform(-1, 1) for _ in range(4096)]
        self.store.save(_state(recurrent_state=values, revision=1))
        loaded = self.store.load("task-1")
        self.assertEqual(loaded.recurrent_state, values)
        self.assertEqual(loaded.revision, 1)

    def test_superseded_revision_is_kept(self):
        self.store.save(_state(pending=["a"], revision=1))
        self.store.save(_state(completed=["a"], revision=2))
        self.assertTrue((self.root / "task-1.rev1.json").exists())
        self.assertEqual(self.store.load("task-1").revision, 2)
        self.assertEqual(self.store.load("task-1").completed, ["a"])
        old = json.loads((self.root / "task-1.rev1.json").read_text())
        self.assertEqual(old["state"]["pending"], ["a"])

    def test_save_rejects_lossy_checkpoint_and_keeps_previous(self):
        self.store.save(_state(pending=["verify citation"], revision=1))
        with self.assertRaises(CheckpointError):
            self.store.save(_state(revision=2))
        loaded = self.store.load("task-1")
        self.assertEqual(loaded.revision, 1)
        self.assertEqual(loaded.pending, ["verify citation"])

    def test_stale_handoff_is_rejected(self):
        self.store.save(_state(revision=1))
        self.store.save(_state(revision=2))
        stale = _state(revision=1)
        with self.assertRaises(CheckpointError):
            self.store.handoff(stale)

    def test_handoff_increments_revision_and_instance(self):
        state = _state(revision=0, instance_index=0)
        self.store.save(state)
        result = self.store.handoff(state)
        self.assertEqual(state.revision, 1)
        self.assertEqual(state.instance_index, 1)
        self.assertEqual(result["next_instance_index"], 1)
        self.assertEqual(self.store.load("task-1").instance_index, 1)

    def test_tampered_state_is_rejected(self):
        self.store.save(_state(revision=1))
        path = self.root / "task-1.json"
        envelope = json.loads(path.read_text())
        envelope["state"]["objective"] = "something else"
        path.write_text(json.dumps(envelope))
        with self.assertRaises(CheckpointError):
            self.store.load("task-1")

    def test_tampered_recurrent_file_is_rejected(self):
        self.store.save(_state(recurrent_state=[0.5, 0.25], revision=1))
        blob = next(self.root.glob("task-1.rev1.state.bin"))
        blob.write_bytes(b"\x00" * 16)
        with self.assertRaises(CheckpointError):
            self.store.load("task-1")

    def test_invalid_task_id_is_rejected(self):
        with self.assertRaises(CheckpointError):
            self.store.load("../escape")


if __name__ == "__main__":
    unittest.main()
