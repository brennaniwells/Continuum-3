# Continuum Harness and Model-Native Architecture Research

**Status:** Research synthesis and proposed engineering direction  
**Updated:** 2026-12-31  
**Scope:** Original Continuum harness, Continuum 3 Native, and the path from runtime-mediated agent behavior toward behavior and computation learned into the model.

> **Central thesis:** Continuum should move as much stable agent intelligence as possible into the model's learned parameters and architecture, while retaining a deliberately small, auditable runtime for capabilities that require real-world authority or persistent external state.

This document records the current research position. It distinguishes implemented reference code, architectural proposals, and hypotheses that still require experiments. It is not a claim that Continuum is already a natively agentic model.

## 1. Executive summary

The original Continuum approach used a model together with a Python harness. The harness supplied the operational machinery around the model: task state, continuation, handoff, checkpointing, tool/runtime coordination, and the lifecycle needed to keep work moving.

The Continuum 3 Native direction is not to discard that work or simply reproduce the harness inside a system prompt. It is to migrate stable decision-making into the model in stages:

- **Learned behavior:** planning, task decomposition, continuation/completion decisions, Dreaming policy, memory prioritization, delegation decisions, and selection of known tools.
- **Architectural capability:** recurrent working state, learned control pathways, and potentially specialized routing or experts.
- **External runtime responsibility:** durable storage, permissions, actual tool execution, process creation, scheduling, and verified observations from the outside world.

The desired result is a model that knows how to operate as Continuum, rather than a general model that must be repeatedly instructed by a large external harness. The runtime remains necessary, but should become a small execution kernel rather than the location where most agent intelligence lives.

## 2. What the original harness contributed

The harness was an important part of the original Continuum design. It provided a practical way to test agent behavior before changing the model itself.

The preserved Continuum-1 reference scaffold in `archive/continuum1-reference/` contains:

| File | Responsibility | Current evidence/status |
|---|---|---|
| `state.py` | Validated, versioned task state: objective, plan, completed and pending work, discoveries, next action, instance index, revision, optional recurrent state | Implemented reference code |
| `handoff.py` | Atomic checkpoint writes, SHA-256 integrity verification, loading, and next-instance handoff records | Implemented reference code; does not launch another process |
| `recurrent.py` | Optional MLX recurrent residual block with gated state updates | Experimental scaffold; not connected to a base-model forward pass |
| `config.py` | Validated architecture configuration and preservation settings | Configuration scaffold; base weights remain frozen |
| `builder.py` | Checkpoint inspection and experimental scaffold generation | Builder scaffold; inspect before relying on generated artifacts |

The archive's own README correctly warns that this is **not a complete agent harness**. In particular, checkpoint handoff does not itself start or schedule another instance; the recurrent bridge is not integrated into a model forward pass; and trained Planning, Perseverance, or Dreaming control heads are not present in this archived scaffold.

### Why preserve the harness?

The harness is the behavioral reference and migration baseline. It makes it possible to:

1. Capture representative Continuum task traces.
2. Define what correct continuation, Dreaming, and handoff behavior looks like.
3. Compare the existing runtime-mediated behavior with a model-native implementation.
4. Retain a fallback while new model pathways are incomplete.
5. Run parity, reliability, and regression tests before removing duplicated runtime logic.

**Do not remove the harness first.** Keep it as a reference implementation until the native path passes explicit acceptance gates.

## 3. What should move into the model

The following split is the current working hypothesis. “Model-native” means learned or architecturally implemented in the model; it does not mean that the model can independently perform external side effects.

| Capability | Model-native target | Runtime still required |
|---|---|---|
| Planning and task decomposition | Learn robust planning policies and plan updates | Supply current task context; validate state transitions |
| Perseverance / control | Learn continue, done, request-input, and related control decisions | Enforce budgets, stop conditions, and protocol validity |
| Dreaming | Learn when to consolidate, what matters, and how to resume | Persist validated checkpoints and preserve provenance |
| Memory prioritization | Learn what to retain, retrieve, and reconcile | Store and retrieve durable records |
| Tool selection | Learn capabilities and schemas for a known tool catalog; construct proposed calls | Discover current tools, authorize, validate, execute, and return real results |
| Recurrent working state | Carry compact latent state across model steps using an architectural recurrence mechanism | Initialize, transfer, reset, version, and checkpoint state |
| Delegation | Learn when to delegate, choose roles, and prepare scoped context | Launch and schedule actual processes; enforce permissions and collect outputs |
| MoE / specialization | Potentially learn routing among specialized experts or pathways | Runtime loads and serves the architecture; deployment manages resource limits |
| Live I/O and external effects | Learn policies for requesting actions | Perform filesystem, network, API, sensor, and other external operations |

A model can learn how to use a tool; its weights cannot themselves perform the live operation. Similarly, a model can learn how to summarize and resume a task; durable cross-session memory still requires storage outside the model process.

## 4. How to internalize Continuum into weights and architecture

There are two distinct levels of integration. They should not be conflated.

### 4.1 Behavioral internalization through training

Start by teaching the base model Continuum's stable policies using curated traces.

Candidate behaviors:

- Plan creation, revision, and progress tracking.
- Continue / done / request-input decisions.
- Dreaming triggers and structured consolidation.
- Retention of critical facts, constraints, unresolved questions, and pending work.
- Tool selection and argument construction for known schemas.
- Delegation decisions and teammate-result reconciliation.
- Recovery from malformed control output and failed actions.

A reversible SFT/LoRA experiment is a sensible first step. Preference optimization can follow when there are reliable comparisons between good and bad trajectories. Include negative examples: premature completion, lost constraints, fabricated tool success, invalid calls, poor summaries, and unnecessary delegation.

This stage teaches the model to make better decisions. **It does not, by itself, add recurrent computation, persistent storage, real tool execution, or parallel processes.**

### 4.2 Architectural integration

Some Continuum capabilities require changes to the model's computation, not merely different training examples.

The current architecture direction includes:

1. **Native control policy:** structured model outputs for continue, done, dream, delegate, and request-input.
2. **Recurrent working state:** a compact state representation that is fed through repeated model computation, rather than relying exclusively on a growing text transcript.
3. **Dreaming pathway:** a learned consolidation and resume policy, coupled to validated external checkpointing.
4. **Native routing / specialization:** investigate experts or specialized pathways for planning, memory, coordination, evaluation, and multimodal work only if experiments show a measurable benefit.
5. **Multimodal preservation:** retain the Recursive / Gemma 4 vision and audio pathways. Continuum integration must not silently turn the base model into a text-only system.

The archived MLX recurrent block is only a starting experiment. It is not proof of a working recurrent model. A real integration must connect the module to the chosen model's forward pass, define how state enters and exits each layer or block, train the new parameters, and verify that the inference backend and export formats preserve the behavior.

### 4.3 What “in the weights” can and cannot mean

- Policies, patterns, and tool knowledge can be represented in learned parameters.
- New recurrent modules, gates, control heads, or experts require architecture changes and trained parameters.
- A latent state can carry information between steps while a process remains active; it is not automatically durable after a restart.
- A model cannot use weights as a substitute for a live filesystem, network connection, permission system, or external process scheduler.
- A model-generated statement that an action succeeded is not evidence that the runtime actually executed it.

The target is therefore **model-native intelligence plus a minimal trusted execution kernel**, not a model with no runtime at all.

## 5. Target Continuum architecture

The proposed system has five major parts:

### A. Recursive foundation model

Use the selected Recursive / Gemma 4 multimodal checkpoint as the foundation. Preserve base capabilities and modality pathways. Record exact checkpoint, tokenizer, inference backend, and export format for every experiment.

### B. Native Continuum policy

Train the model to decide what to do next, including planning, continuation, completion, Dreaming, delegation, and tool selection. Keep machine-readable control fields separate from ordinary user-facing text.

### C. Recurrent working-state mechanism

Investigate a recurrent transformer, state-space component, or another architecture compatible with the selected model and backend. The mechanism must demonstrate long-horizon benefits over context-only summaries and must have well-defined initialization, update, reset, and recovery semantics.

### D. Minimal runtime kernel

Retain only the responsibilities that require trusted external execution:

- Protocol parsing and validation.
- Permission checks and policy enforcement.
- Real tool execution and observation capture.
- Durable checkpoint and memory storage.
- State transfer and recovery.
- Process and teammate scheduling.
- Resource budgets, logging, and verification.

The runtime must fail closed on malformed or unknown actions. It must never treat model-proposed output as proof of execution.

### E. Evaluation and migration layer

Run the old harness and new native path side by side. Compare them on the same tasks, seeds, tools, budgets, and evaluation criteria. Maintain rollback until the new path demonstrates parity or a documented improvement.

## 6. Control protocol and state

The existing Continuum vocabulary should remain recognizable while the protocol is versioned and formalized.

Current request shape:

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

This is a legacy protocol shape, not yet a complete Continuum 3 schema. Before implementation, specify:

- Whether `off` means no marker or an explicit marker.
- Versioned fields for delegation, tool requests, and state handoff.
- Strict parsing and validation rules.
- Behavior for malformed, truncated, or unknown actions.
- Separation of user-facing text, model reasoning channels (where applicable), and machine-action fields.
- Compatibility and migration rules for earlier protocol versions.

The canonical task state should preserve the objective, constraints, plan, completed and pending work, verified observations and their provenance, assumptions, unresolved questions, memory references, teammate assignments, checkpoint revision, and protocol version.

The model may propose updates. The runtime validates and commits them. Dreaming must not erase provenance or silently turn assumptions into facts.

## 7. Research directions already identified

The existing research ledger identifies several relevant directions. These are leads and hypotheses, not endorsements or confirmed dependencies.

| Research direction | Relevance to Continuum | Question to test |
|---|---|---|
| QLoRA tool-knowledge internalization | Learning a fixed tool catalog and common usage patterns | Does it reduce prompt overhead while generalizing to changed arguments and retaining base capability? |
| PEARL / predictive embeddings | Predictive latent representations of multimodal or tool trajectories | Which constrained prediction tasks benefit, and where does this stop being equivalent to real tool execution? |
| Recurrent Transformer work | Repeated computation and effective depth | Can recurrence improve long-horizon performance at acceptable latency and memory cost? |
| Latent Recurrent Transformer work | Stateful latent recurrence and training strategies | Which state design is stable and compatible with the target inference stack? |
| Native MoE / specialized pathways | Learned routing and capacity allocation | Does it outperform dense plus adapters at the actual deployment budget? |

### Initial reading list

1. **Internalizing Tool Knowledge in Small Language Models via QLoRA Fine-Tuning** — https://arxiv.org/html/2605.17774v1
2. **Multimodal Latent Reasoning via Predictive Embeddings (PEARL)** — https://arxiv.org/html/2604.08065v2
3. **The Recurrent Transformer: Greater Effective Depth and Efficient Decoding** — https://arxiv.org/abs/2604.21215
4. **Latent Recurrent Transformer: Architecture Exploration, Training Strategies, and Scaling Behavior** — https://aclanthology.org/2026.findings-emnlp.2281/

For each source, verify publication status, methods, code availability, model configuration, and whether reported results are reproducible before treating it as an engineering dependency.

### External comparison to review

**Oscilla — “OS Inference M5”**: https://www.oscilla.ai/journal/os-inference-m5/

This was raised as a possible parallel direction during the December 31, 2026 discussion. Treat it as a comparison target for a future side-by-side analysis of model-native inference, recurrent/stateful computation, and the boundary between model and runtime. Do not infer technical equivalence from a high-level resemblance; compare concrete mechanisms, training methods, runtime responsibilities, and measured results.

## 8. Staged research and implementation plan

### Stage 0 — Baseline and protocol freeze

- Identify the exact Recursive checkpoint, tokenizer, multimodal stack, backend, and export formats.
- Preserve the original harness and representative task traces.
- Freeze a versioned control protocol and canonical task-state schema.
- Establish baseline results for the base model and harness-based Continuum.

**Gate:** reproducible baseline runs and an unambiguous reference behavior.

### Stage 1 — Native control-policy training

- Curate traces for planning, continuation, completion, Dreaming, delegation, and tool selection.
- Start with reversible LoRA/SFT.
- Include negative and malformed-output examples.
- Compare base model, harness-based model, and trained model.

**Gate:** improved control accuracy without unacceptable general or multimodal regression.

### Stage 2 — Dreaming and memory-state quality

- Train structured consolidation and resume behavior.
- Validate checkpoint content before persistence.
- Measure critical-fact retention, pending-work retention, provenance, compression, and resumption.

**Gate:** repeated Dreaming cycles preserve required task invariants.

### Stage 3 — Recurrent working state

- Prototype candidate recurrence designs independently.
- Integrate only after backend compatibility is demonstrated.
- Ablate state size, recurrence depth, truncation, reset behavior, and multimodal references.

**Gate:** measurable long-horizon benefit over context-only summaries, with stable training and inference.

### Stage 4 — Delegation and orchestration policy

- Train delegation decisions and result reconciliation.
- Keep process creation, permissions, and scheduling in the runtime.
- Test no-delegation, one-teammate, and up-to-three-teammate cases, including conflicting results.

**Gate:** delegation improves outcomes enough to justify its compute and orchestration cost.

### Stage 5 — MoE / adapters

Compare dense baseline, dense plus specialized adapters, and a native MoE candidate. Measure quality, routing stability, expert utilization, memory, latency, and export support.

**Gate:** reproducible net benefit at the intended deployment budget.

### Stage 6 — Distillation and runtime reduction

Distill successful multi-step trajectories into the native model where appropriate. Remove duplicated harness policy only behind feature flags and after parity tests.

**Gate:** no unacceptable loss in safety, reliability, tool correctness, multimodal behavior, or recoverability.

### Stage 7 — Release qualification

Run the full evaluation matrix, export/import tests, interrupted-session recovery, long-running tasks, and regression suite. Publish limitations and rollback instructions.

## 9. Required evaluation matrix

| Area | Required measurements |
|---|---|
| Control | Continue / done / dream / delegate accuracy; invalid-action rate |
| Planning | Task success, plan adherence, unnecessary steps |
| Dreaming | Critical-fact retention, pending-work retention, provenance accuracy |
| Memory | Retrieval precision/recall; stale and conflicting memory handling |
| Recurrent state | Long-horizon success, state size, reset and recovery correctness |
| Teammates | Delegation precision, merge quality, conflict handling, cost |
| Tools | Schema validity, authorization correctness, real execution success |
| Multimodal | Quality by modality; retention relative to base model |
| General capability | Benchmark regression and instruction-following retention |
| Systems | Latency, throughput, peak memory, crash and recovery behavior |

Every experiment should record a unique ID, hypothesis, code commit, model/checkpoint hashes, dataset version, filtering rules, training configuration, random seed, evaluation setup, baseline and candidate metrics, failure analysis, and an accept/revise/reject decision.

## 10. Non-negotiable engineering principles

1. **Model owns intelligence; runtime owns execution.**
2. Preserve the Recursive/Gemma 4 foundation and multimodal pathways.
3. Treat SFT/LoRA as behavioral internalization, not as a substitute for architectural recurrence.
4. Keep durable storage, permissions, external effects, and process scheduling outside model weights.
5. Preserve the original harness until the native path passes parity and regression gates.
6. Validate every model-proposed action before execution.
7. Never claim a tool ran or succeeded without a real runtime result.
8. Prefer reversible experiments and explicit ablations over premature architectural commitment.
9. Record negative results as carefully as positive results.
10. Reduce the runtime only when measured evidence shows that a responsibility has been safely internalized or is no longer needed.

## 11. Current status and next decisions

**Established:** the Continuum 3 repository contains an architecture proposal, research ledger, experimental roadmap, Python reference kernel, tests, and an archived Continuum-1 scaffold.

**Not yet established:** trained Continuum-native weights, a recurrent block connected to Recursive's forward pass, trained control heads, production-grade Dreaming, native teammate execution, or a validated replacement for the original harness.

The next technical decisions are:

1. Select and pin the exact Recursive/Gemma 4 checkpoint and inference backend.
2. Recover representative traces from the original Continuum harness and define the baseline suite.
3. Freeze the versioned control protocol and canonical task-state schema.
4. Run a reversible control-policy SFT/LoRA experiment.
5. In parallel, design and benchmark a true forward-pass recurrent integration without claiming it is complete until trained and evaluated.

---

**Working conclusion:** Continuum's long-term value is not a larger harness. It is a model that has learned Continuum's operating policies and has the architectural machinery to sustain useful state and control across extended work—paired with the smallest runtime that can safely execute, persist, and verify what the model cannot do by itself.
