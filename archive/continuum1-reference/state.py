"""Validated, versioned task state for instance handoff."""
from __future__ import annotations

import json, math, re
from dataclasses import asdict, dataclass, field
from typing import Any
MAX_STATE_BYTES=65536
_ID=re.compile(r"^[A-Za-z0-9_-]{1,80}$")

def _text(value,name,limit=12000):
    if not isinstance(value,str) or not value.strip() or len(value)>limit: raise ValueError(f"Invalid {name}")
    return value

def _strings(value,name):
    if not isinstance(value,list) or len(value)>256: raise ValueError(f"Invalid {name}")
    return [_text(x,name,2000) for x in value]

@dataclass
class ContinuumTaskState:
    task_id: str
    objective: str
    plan: list[str]=field(default_factory=list)
    completed: list[str]=field(default_factory=list)
    pending: list[str]=field(default_factory=list)
    discoveries: list[str]=field(default_factory=list)
    next_action: str="Resume by reviewing pending tasks."
    instance_index: int=0
    revision: int=0
    recurrent_state: list[float]|None=None
    schema_version: int=1

    def validate(self):
        if not isinstance(self.task_id,str) or not _ID.fullmatch(self.task_id): raise ValueError("Invalid task_id")
        _text(self.objective,"objective"); _text(self.next_action,"next_action",2000)
        for key in ("plan","completed","pending","discoveries"): setattr(self,key,_strings(getattr(self,key),key))
        for key in ("instance_index","revision","schema_version"):
            if type(getattr(self,key)) is not int or getattr(self,key)<0: raise ValueError(f"Invalid {key}")
        if self.schema_version!=1: raise ValueError("Unsupported state schema")
        if self.recurrent_state is not None:
            if not isinstance(self.recurrent_state,list) or len(self.recurrent_state)>4096: raise ValueError("Invalid recurrent_state size")
            for x in self.recurrent_state:
                if isinstance(x,bool) or not isinstance(x,(int,float)): raise ValueError("Recurrent state must be finite numbers")
                if isinstance(x,float) and not math.isfinite(x): raise ValueError("Recurrent state must be finite numbers")
                if isinstance(x,int) and abs(x)>=2**1024: raise ValueError("Recurrent state values must fit in float range")

    def to_dict(self):
        """JSON-safe payload. recurrent_state is excluded: it is stored as a separate hashed binary file."""
        self.validate(); data=asdict(self); data["recurrent_state"]=None
        encoded=json.dumps(data,ensure_ascii=False,separators=(",",":"),allow_nan=False).encode()
        if len(encoded)>MAX_STATE_BYTES: raise ValueError("Task state exceeds 64 KiB")
        return data

    @classmethod
    def from_dict(cls,data:Any):
        allowed={"task_id","objective","plan","completed","pending","discoveries","next_action","instance_index","revision","recurrent_state","schema_version"}
        if not isinstance(data,dict) or set(data)-allowed: raise ValueError("Unknown task-state fields")
        state=cls(**data); state.validate(); return state


def validate_transition(previous: "ContinuumTaskState", candidate: "ContinuumTaskState") -> None:
    """Reject checkpoints that change identity, go backwards, or silently drop critical work or findings."""
    if candidate.task_id != previous.task_id:
        raise ValueError("checkpoint task_id mismatch")
    if candidate.objective != previous.objective:
        raise ValueError("checkpoint objective mismatch")
    if candidate.revision <= previous.revision:
        raise ValueError("checkpoint revision must increase")
    dropped_pending = set(previous.pending) - set(candidate.pending) - set(candidate.completed)
    if dropped_pending:
        raise ValueError("checkpoint dropped pending work without completing it: " + ", ".join(sorted(dropped_pending)))
    if not set(previous.completed).issubset(candidate.completed):
        raise ValueError("checkpoint un-completed previously completed work")
    if not set(previous.discoveries).issubset(candidate.discoveries):
        raise ValueError("checkpoint dropped previously recorded discoveries")
