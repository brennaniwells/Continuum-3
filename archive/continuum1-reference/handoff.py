"""Atomic checkpoint persistence and integrity-checked handoff records."""
import hashlib,json,os,tempfile
from dataclasses import replace
from pathlib import Path
from .state import ContinuumTaskState,_ID
class CheckpointError(RuntimeError): pass
class CheckpointStore:
    def __init__(self,root):
        self.root=Path(root).expanduser().resolve(); self.root.mkdir(parents=True,exist_ok=True)
    def save(self,state):
        payload=state.to_dict(); canonical=json.dumps(payload,sort_keys=True,ensure_ascii=False,separators=(",",":"),allow_nan=False).encode()
        digest=hashlib.sha256(canonical).hexdigest(); envelope={"format":"continuum1-checkpoint","version":1,"sha256":digest,"state":payload}
        raw=(json.dumps(envelope,indent=2,ensure_ascii=False,allow_nan=False)+"\n").encode(); target=self.root/(state.task_id+".json")
        fd,tmp=tempfile.mkstemp(prefix="."+state.task_id+"-",suffix=".tmp",dir=self.root)
        try:
            with os.fdopen(fd,"wb") as stream: stream.write(raw); stream.flush(); os.fsync(stream.fileno())
            try: os.chmod(tmp,0o600)
            except OSError: pass
            os.replace(tmp,target)
        finally:
            try: os.unlink(tmp)
            except FileNotFoundError: pass
        self._fsync_directory()
        return {"task_id":state.task_id,"path":str(target),"sha256":digest,"bytes":len(raw),"revision":state.revision}
    def _fsync_directory(self):
        """Best-effort directory fsync so the rename itself survives a crash (no-op where unsupported)."""
        try:
            fd=os.open(self.root,os.O_RDONLY)
        except OSError:
            return
        try: os.fsync(fd)
        except OSError: pass
        finally: os.close(fd)
    def load(self,task_id):
        if not isinstance(task_id,str) or not _ID.fullmatch(task_id): raise CheckpointError("Invalid task ID")
        try:
            raw=(self.root/(task_id+".json")).read_bytes()
            if len(raw)>70*1024: raise CheckpointError("Checkpoint exceeds size limit")
            item=json.loads(raw.decode("utf-8"))
        except CheckpointError: raise
        except (OSError,UnicodeDecodeError,json.JSONDecodeError) as exc: raise CheckpointError("Checkpoint cannot be read") from exc
        if not isinstance(item,dict) or set(item)!={"format","version","sha256","state"} or item["format"]!="continuum1-checkpoint" or item["version"]!=1: raise CheckpointError("Invalid checkpoint envelope")
        try: canonical=json.dumps(item["state"],sort_keys=True,ensure_ascii=False,separators=(",",":"),allow_nan=False).encode()
        except (TypeError,ValueError) as exc: raise CheckpointError("Invalid checkpoint JSON") from exc
        if hashlib.sha256(canonical).hexdigest()!=item["sha256"]: raise CheckpointError("Checkpoint integrity verification failed")
        try: state=ContinuumTaskState.from_dict(item["state"])
        except (TypeError,ValueError) as exc: raise CheckpointError("Invalid task-state payload") from exc
        if state.task_id!=task_id: raise CheckpointError("Task ID mismatch")
        return state
    def handoff(self,state):
        """Persist a next-instance checkpoint; this does not launch a process."""
        nxt=replace(state,instance_index=state.instance_index+1,revision=state.revision+1)
        result=self.save(nxt)  # caller's state is untouched if the save fails
        state.instance_index,state.revision=nxt.instance_index,nxt.revision
        return {**result,"next_instance_index":state.instance_index,"handoff_ready":True}
