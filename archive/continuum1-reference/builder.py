"""Read-only checkpoint inspection and verified Continuum-1 scaffold generation."""
import hashlib,json,re,shutil,uuid
from datetime import datetime,timezone
from pathlib import Path
from .config import Continuum1Config
WEIGHT_SUFFIXES={".safetensors",".bin",".pt",".pth",".npz",".gguf"}
NAME_RE=re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,79}$")
def _now(): return datetime.now(timezone.utc).isoformat()
def _find_int(sources,keys):
    for source in sources:
        for key in keys:
            value=source.get(key)
            if type(value) is int and value>0: return value
    return None
def inspect_checkpoint(model_path,model_ref=None):
    path=Path(model_path).expanduser().resolve()
    if not path.is_dir(): raise ValueError("Select a downloaded checkpoint directory")
    cfgpath=path/"config.json"
    if not cfgpath.is_file(): raise ValueError("Checkpoint has no config.json")
    try: cfg=json.loads(cfgpath.read_text(encoding="utf-8"))
    except (OSError,UnicodeDecodeError,json.JSONDecodeError) as exc: raise ValueError("Checkpoint config.json is invalid") from exc
    if not isinstance(cfg,dict): raise ValueError("Model config must be a JSON object")
    weights=sorted(p.name for p in path.iterdir() if p.is_file() and p.suffix.lower() in WEIGHT_SUFFIXES and p.stat().st_size>0)
    if not weights: raise ValueError("No non-empty model weight files were found")
    tc=cfg.get("text_config") if isinstance(cfg.get("text_config"),dict) else {}; sources=[tc,cfg]
    hidden=_find_int(sources,("hidden_size","d_model","n_embd","dim")); layers=_find_int(sources,("num_hidden_layers","n_layer","num_layers","n_layers")); heads=_find_int(sources,("num_attention_heads","n_head","num_heads"))
    architectures=cfg.get("architectures") or []; architectures=[architectures] if isinstance(architectures,str) else architectures
    architectures=[str(v) for v in architectures if isinstance(v,(str,int,float))]; mtype=str(tc.get("model_type") or cfg.get("model_type") or "unknown")
    arch=" ".join(architectures).lower(); mm=isinstance(cfg.get("vision_config"),dict) or any(k in arch for k in ("vision","gemma4","qwen2vl","qwen2_5vl")) or mtype.lower() in {"gemma4","paligemma","llava","qwen2_vl","qwen2_5_vl"}
    if hidden:
        blockers=["A backbone-specific forward-path adapter is required before the recurrent bridge can run inside this model."]
    else:
        blockers=["Could not identify hidden_size/d_model/n_embd in config.json."]
    return {"model_ref":model_ref or path.name,"model_path":str(path),"model_type":mtype,"architectures":architectures,"hidden_size":hidden,"num_hidden_layers":layers,"num_attention_heads":heads,"has_vision_config":isinstance(cfg.get("vision_config"),dict),"has_multimodal_config":mm,"weight_files":weights[:30],"weight_file_count":len(weights),"config_sha256":hashlib.sha256(cfgpath.read_bytes()).hexdigest(),"compatibility":"candidate_requires_model_adapter" if hidden else "blocked_missing_hidden_size","blockers":blockers}
def validate_project(project_dir):
    root=Path(project_dir).expanduser().resolve()
    try: manifest=json.loads((root/"project.json").read_text(encoding="utf-8")); arch=json.loads((root/"architecture.json").read_text(encoding="utf-8"))
    except (OSError,ValueError) as exc: raise ValueError("Project metadata is missing or invalid") from exc
    if not isinstance(manifest,dict) or manifest.get("architecture")!="continuum-1" or not isinstance(arch,dict): raise ValueError("Invalid project architecture metadata")
    artifacts=manifest.get("artifacts")
    if not isinstance(artifacts,list) or not artifacts: raise ValueError("No project artifacts listed")
    checked=[]
    for item in artifacts:
        if not isinstance(item,dict) or not isinstance(item.get("path"),str) or not isinstance(item.get("sha256"),str): raise ValueError("Invalid artifact entry")
        path=(root/item["path"]).resolve()
        if root not in path.parents or not path.is_file(): raise ValueError("Artifact missing or outside project directory")
        if hashlib.sha256(path.read_bytes()).hexdigest()!=item["sha256"]: raise ValueError("Artifact integrity failed: "+item["path"])
        checked.append(item["path"])
    return {"valid":True,"checked_files":checked,"architecture":arch.get("architecture"),"status":manifest.get("status")}
def build_project(model_path,projects_root,*,model_ref,name,recurrence_steps=2,state_size=None,preserve_multimodal=True):
    if not isinstance(name,str) or not NAME_RE.fullmatch(name): raise ValueError("Invalid project name")
    info=inspect_checkpoint(model_path,model_ref)
    if info["hidden_size"] is None: raise ValueError("Model hidden size could not be identified")
    config=Continuum1Config(info["hidden_size"],state_size or info["hidden_size"],recurrence_steps,preserve_multimodal=bool(preserve_multimodal and info["has_multimodal_config"]))
    root=Path(projects_root).expanduser().resolve(); root.mkdir(parents=True,exist_ok=True); pid=uuid.uuid4().hex[:12]; project=root/pid; project.mkdir()
    runtime=project/"runtime"/"continuum1"; runtime.mkdir(parents=True)
    for part in ("__init__.py","config.py","state.py","handoff.py","recurrent.py"): shutil.copy2(Path(__file__).parent/part,runtime/part)
    architecture={"architecture":"continuum1_recurrent_residual","version":"0.1.0","base_model":model_ref,"model_type":info["model_type"],"hidden_size":config.hidden_size,"state_size":config.state_size,"recurrence_steps":config.recurrence_steps,"initialization":config.initialization,"initial_output_residual":"zero","base_weights":"preserved_and_frozen","multimodal_policy":"preserve_existing_pathways" if config.preserve_multimodal else "not_configured","modules":{"planning":"interface scaffolded; no trained control head","perseverance":"runtime policy interface scaffolded; not trained","dreaming":"checkpoint schema scaffolded; compressor not trained","handoff":"versioned task state and atomic checkpoint store implemented","recurrent_state":"MLX recurrent bridge provided; base forward pass not patched"},"training_status":"not_trained","base_model_forward_integration":"not_implemented","weight_output_status":"not_modified"}
    (project/"architecture.json").write_text(json.dumps(architecture,indent=2)+"\n"); (project/"compatibility.json").write_text(json.dumps(info,indent=2)+"\n")
    plan=f"""# {name} — Continuum-1 experimental build\n\n- Project ID: {pid}\n- Base model: {model_ref}\n- Backbone: {info['model_type']}\n- Hidden size: {info['hidden_size']}\n- State size: {config.state_size}\n- Recurrent steps: {config.recurrence_steps}\n\n## Status\n\nVerified architecture scaffold only. Base checkpoint files are preserved. The MLX bridge uses a zero-initialized output projection, but no backbone forward integration, training, weight merge, or deployable model export has occurred.\n\n## Required gates\n\n1. Implement a backbone-specific model adapter.\n2. Attach recurrent state at a transformer boundary.\n3. Thread state through prefill/decode and fresh-instance handoff.\n4. Add Planning, Perseverance, and Dreaming control pathways.\n5. Prove numerical parity and multimodal regression coverage.\n6. Train new parameters and evaluate before export.\n"""
    (project/"BUILD_PLAN.md").write_text(plan,encoding="utf-8")
    artifacts=[]
    for f in sorted(project.rglob("*")):
        if f.is_file() and f.name!="project.json": artifacts.append({"path":f.relative_to(project).as_posix(),"sha256":hashlib.sha256(f.read_bytes()).hexdigest(),"bytes":f.stat().st_size})
    manifest={"id":pid,"name":name,"architecture":"continuum-1","status":"scaffold_ready","base_model":model_ref,"base_model_path":str(Path(model_path).resolve()),"created_at":_now(),"training_status":"not_started","weight_output_status":"not_modified","next_required_gate":"backbone_forward_integration","artifacts":artifacts}
    (project/"project.json").write_text(json.dumps(manifest,indent=2)+"\n"); manifest["validation"]=validate_project(project); (project/"project.json").write_text(json.dumps(manifest,indent=2)+"\n")
    return {**manifest,"project_path":str(project),"architecture_config":architecture,"compatibility":info}
