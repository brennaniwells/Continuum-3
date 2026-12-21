# Continuum 3 Native — Architecture

**Status:** Proposed architecture; decisions remain subject to experiments.

## 1. Objective

Move stable agent behaviors into Recursive's model parameters and architecture while retaining a small runtime for real-world effects. The target separation is:

- **Model:** decides, plans, prioritizes, routes, and emits structured action/control requests.
- **Runtime:** validates requests, enforces permissions, executes tools, persists state, schedules processes, and returns observations.

Weights alone cannot perform live I/O or retain mutable state after a process exits.

## 2. Logical architecture

1. **Foundation model:** Recursive / Gemma 4 multimodal base. Preserve text, image, and audio pathways and the original model's task capability.
2. **Native control policy:** learned continue / done / dream / delegate / request-input decisions.
3. **Recurrent working state:** compact state carried across model steps. Exact architecture (recurrent transformer, state-space component, or another compatible design) is an open research decision.
4. **Dreaming policy:** learned trigger, prioritization, consolidation, and resume behavior.
5. **Native routing:** optional experts or adapters for planning, reasoning, memory, coordination, evaluation, and multimodal work. Physical expert count is not fixed.
6. **Minimal runtime kernel:** durable state store, permission boundary, tool executor, model-state adapter, and parallel teammate scheduler.

## 3. Control protocol

Preserve compatibility with the current Continuum vocabulary while versioning the schema. Existing request shape:

```json
{
  "perseverance": {
    "mode": "off | balanced | unlimited",
    "steer": null,
    "queue": []
  }
}
```

Existing model-side control marker:

```text
<perseverance mode="balanced|unlimited" status="continue|done|dream" />
```

The protocol must be formally specified before implementation. In particular:
- Define whether `off` is represented by no marker or an explicit marker.
- Define a versioned schema for delegation, tool requests, and state handoff.
- Validate all model-produced structured output at the runtime boundary.
- Treat malformed or unknown actions as non-executable.
- Keep model reasoning text separate from machine-action fields.

## 4. State model

The canonical task state should include:
- task and session identifiers;
- objective and constraints;
- completed and pending work;
- verified observations with provenance;
- assumptions and unresolved questions;
- memory references;
- teammate assignments and status;
- last successful checkpoint and protocol version.

The model may propose state updates; the runtime validates and commits them. Dreaming must preserve provenance and distinguish facts from assumptions.

## 5. Dreaming lifecycle

1. Trigger: model policy identifies context pressure, a checkpoint, or a task transition.
2. Extract: identify goal, constraints, decisions, verified facts, pending work, and references.
3. Compress: create a compact resumable state.
4. Validate: compare critical fields and unresolved tasks against the pre-Dreaming state.
5. Persist: runtime commits a versioned checkpoint.
6. Resume: model receives the checkpoint and continues.

Never discard the only copy of a task state before a validated checkpoint is persisted.

## 6. Teammates

Target up to three parallel teammate instances. The model selects whether to delegate, chooses a role, and prepares scoped context. The runtime:
- starts and schedules instances;
- enforces per-task permissions and resource limits;
- records status and outputs;
- returns results to the coordinator.

Teammate outputs are untrusted observations until checked. The coordinator should reconcile conflicts and cite provenance in its final state.

## 7. Tool-use boundary

The model learns tool capabilities, schemas, selection, and argument construction. The runtime remains responsible for:
- discovering currently available tools;
- validating schema and authorization;
- executing the actual operation;
- recording real results and errors;
- preventing fabricated execution claims.

Tool catalog changes must not require a full model retrain. Runtime schema injection or retrieval remains available for new tools.

## 8. Multimodal invariants

- Retain the foundation model's vision and audio pathways.
- Do not replace multimodal training with text-only control traces.
- Preserve references or compact representations for multimodal evidence through Dreaming.
- Test modality-specific task performance before and after every training stage.
- Verify recurrent-state and routing changes do not bypass modality encoders or decoders.

## 9. Migration strategy

Do not remove the current harness first. Run the existing implementation and Native prototype side by side. Migrate one capability at a time, retain rollback paths, and remove duplicate harness logic only after parity and reliability gates pass.

## 10. Open architecture decisions

- Which Gemma 4 / Recursive checkpoint and inference backend are the initial target?
- Which recurrent-state design is compatible with the chosen backend and multimodal stack?
- Is MoE justified by measured gains over a dense model plus adapters?
- What is the minimal canonical state schema?
- Which protocol changes require backward compatibility?
- What quantization and export formats must preserve the new modules?
