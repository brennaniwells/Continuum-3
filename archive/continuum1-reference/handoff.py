"""Atomic checkpoint persistence with revision history and integrity-checked handoff records.

Layout under the store root, for task ``T`` at revision ``N``:

- ``T.json``                 current checkpoint envelope (JSON, atomically replaced)
- ``T.rev<N>.json``          history copy of each superseded checkpoint
- ``T.rev<N>.state.bin``     recurrent state for revision N (little-endian float64), if any

Every save is checked against the checkpoint currently on disk with ``validate_transition``.
Writers are not locked: two concurrent writers can still race between the check and the replace.
Run one writer per task.
"""
from __future__ import annotations

import array
import hashlib
import json
import os
import shutil
import sys
import tempfile
from dataclasses import replace
from pathlib import Path

from .state import ContinuumTaskState, _ID, validate_transition

FORMAT = "continuum1-checkpoint"
VERSION = 2
SUPPORTED_VERSIONS = (1, 2)
MAX_ENVELOPE_BYTES = 70 * 1024


class CheckpointError(RuntimeError):
    pass


def _canonical(payload) -> bytes:
    return json.dumps(payload, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode()


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _encode_floats(values) -> bytes:
    arr = array.array("d", values)
    if sys.byteorder == "big":
        arr.byteswap()
    return arr.tobytes()


def _decode_floats(data: bytes, count: int):
    if len(data) != count * 8:
        raise CheckpointError("Recurrent state file has the wrong length")
    arr = array.array("d")
    arr.frombytes(data)
    if sys.byteorder == "big":
        arr.byteswap()
    return list(arr)


class CheckpointStore:
    def __init__(self, root):
        self.root = Path(root).expanduser().resolve()
        self.root.mkdir(parents=True, exist_ok=True)

    # ----- paths and low-level writes -------------------------------------

    def _current_path(self, task_id: str) -> Path:
        return self.root / f"{task_id}.json"

    def _atomic_write(self, target: Path, data: bytes) -> None:
        fd, tmp = tempfile.mkstemp(prefix="." + target.name + "-", suffix=".tmp", dir=self.root)
        try:
            with os.fdopen(fd, "wb") as stream:
                stream.write(data)
                stream.flush()
                os.fsync(stream.fileno())
            try:
                os.chmod(tmp, 0o600)
            except OSError:
                pass
            os.replace(tmp, target)
        finally:
            try:
                os.unlink(tmp)
            except FileNotFoundError:
                pass

    def _fsync_directory(self) -> None:
        """Best-effort directory fsync so renames survive a crash (no-op where unsupported)."""
        try:
            fd = os.open(self.root, os.O_RDONLY)
        except OSError:
            return
        try:
            os.fsync(fd)
        except OSError:
            pass
        finally:
            os.close(fd)

    # ----- read path -------------------------------------------------------

    def _read_envelope(self, path: Path, task_id: str) -> ContinuumTaskState:
        try:
            raw = path.read_bytes()
            if len(raw) > MAX_ENVELOPE_BYTES:
                raise CheckpointError("Checkpoint exceeds size limit")
            item = json.loads(raw.decode("utf-8"))
        except CheckpointError:
            raise
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise CheckpointError("Checkpoint cannot be read") from exc
        if (not isinstance(item, dict) or item.get("format") != FORMAT
                or item.get("version") not in SUPPORTED_VERSIONS
                or not {"format", "version", "sha256", "state"} <= set(item)):
            raise CheckpointError("Invalid checkpoint envelope")
        try:
            canonical = _canonical(item["state"])
        except (TypeError, ValueError) as exc:
            raise CheckpointError("Invalid checkpoint JSON") from exc
        if _sha(canonical) != item["sha256"]:
            raise CheckpointError("Checkpoint integrity verification failed")
        try:
            state = ContinuumTaskState.from_dict(item["state"])
        except (TypeError, ValueError) as exc:
            raise CheckpointError("Invalid task-state payload") from exc
        if state.task_id != task_id:
            raise CheckpointError("Task ID mismatch")
        recurrent = item.get("recurrent")
        if recurrent is not None:
            if not isinstance(recurrent, dict) or set(recurrent) != {"file", "count", "sha256"}:
                raise CheckpointError("Invalid recurrent state reference")
            blob_path = self.root / recurrent["file"]
            if blob_path.parent != self.root:
                raise CheckpointError("Recurrent state file must live in the store root")
            try:
                blob = blob_path.read_bytes()
            except OSError as exc:
                raise CheckpointError("Recurrent state cannot be read") from exc
            if _sha(blob) != recurrent["sha256"]:
                raise CheckpointError("Recurrent state integrity verification failed")
            state.recurrent_state = _decode_floats(blob, recurrent["count"])
            try:
                state.validate()
            except ValueError as exc:
                raise CheckpointError("Invalid recurrent state") from exc
        return state

    def load(self, task_id):
        if not isinstance(task_id, str) or not _ID.fullmatch(task_id):
            raise CheckpointError("Invalid task ID")
        return self._read_envelope(self._current_path(task_id), task_id)

    def _load_or_none(self, task_id):
        path = self._current_path(task_id)
        if not path.exists():
            return None
        return self._read_envelope(path, task_id)

    # ----- write path ------------------------------------------------------

    def save(self, state):
        if not isinstance(state.task_id, str) or not _ID.fullmatch(state.task_id):
            raise CheckpointError("Invalid task ID")
        previous = self._load_or_none(state.task_id)
        if previous is not None:
            try:
                validate_transition(previous, state)
            except ValueError as exc:
                raise CheckpointError(str(exc)) from exc

        tid, rev = state.task_id, state.revision
        recurrent_ref = None
        if state.recurrent_state is not None:
            blob = _encode_floats(state.recurrent_state)
            blob_name = f"{tid}.rev{rev}.state.bin"
            self._atomic_write(self.root / blob_name, blob)
            recurrent_ref = {"file": blob_name, "count": len(state.recurrent_state), "sha256": _sha(blob)}

        payload = replace(state, recurrent_state=None).to_dict()
        digest = _sha(_canonical(payload))
        envelope = {"format": FORMAT, "version": VERSION, "sha256": digest, "state": payload, "recurrent": recurrent_ref}
        raw = (json.dumps(envelope, indent=2, ensure_ascii=False, allow_nan=False) + "\n").encode()

        target = self._current_path(tid)
        if previous is not None:
            history = self.root / f"{tid}.rev{previous.revision}.json"
            if not history.exists():
                shutil.copy2(target, history)
        self._atomic_write(target, raw)
        self._fsync_directory()
        return {"task_id": tid, "path": str(target), "sha256": digest, "bytes": len(raw), "revision": rev}

    def handoff(self, state):
        """Persist a next-instance checkpoint; this does not launch a process."""
        nxt = replace(state, instance_index=state.instance_index + 1, revision=state.revision + 1)
        result = self.save(nxt)  # caller's state is untouched if the save fails
        state.instance_index, state.revision = nxt.instance_index, nxt.revision
        return {**result, "next_instance_index": state.instance_index, "handoff_ready": True}
