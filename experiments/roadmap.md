# Experimental Roadmap

## Stage 0 — Baseline and protocol freeze

**Deliverables**
- Identify exact Recursive checkpoint, tokenizer, multimodal stack, inference backend, and export formats.
- Archive current Continuum 3 harness behavior and representative traces.
- Version the control protocol and define a canonical task-state schema.
- Build baseline tests for base Recursive and current harness-based Continuum.

**Gate:** reproducible baseline runs and no ambiguity about the reference behavior.

## Stage 1 — Native control-policy SFT

Train on curated traces for planning, continue/done decisions, Dreaming triggers, delegation decisions, and tool selection.

Start with LoRA as a reversible experiment. Include negative examples and malformed-output cases. Compare against base model and existing harness.

**Gate:** improved control accuracy without unacceptable regression in general or multimodal capability.

## Stage 2 — Dreaming and state representation

Train structured consolidation and resume behavior. Add runtime-side validation and checkpoint persistence before any state replacement.

Measure critical-fact retention, pending-task retention, provenance accuracy, compression ratio, and successful resumption.

**Gate:** validated checkpoints preserve all required task invariants across repeated cycles.

## Stage 3 — Recurrent working state

Select candidate recurrence designs only after checking compatibility with the target architecture and inference backend. Prototype independently before integrating.

Ablate state size, recurrence depth, truncation, reset behavior, and multimodal evidence references.

**Gate:** measurable long-horizon benefit over context-only summaries, with stable training and inference.

## Stage 4 — Teammate policy and orchestration

Train delegation decisions and result reconciliation. Keep process creation, permissions, and scheduling in the runtime.

Test no-delegation, one-teammate, and up-to-three-teammate cases; include conflicting and low-quality teammate outputs.

**Gate:** delegation improves task outcomes enough to justify scheduling and compute costs.

## Stage 5 — MoE / adapters

Compare:
- dense baseline;
- dense + specialized LoRA/adapters;
- native MoE candidate.

Measure quality, routing stability, expert utilization, memory, latency, and export support. Do not assume MoE wins.

**Gate:** reproducible net benefit at the intended deployment budget.

## Stage 6 — Distillation and runtime reduction

Distill successful multi-step traces into the native model where appropriate. Remove duplicated harness policy only behind feature flags and after parity tests.

**Gate:** no loss of safety, reliability, tool correctness, multimodal behavior, or recoverability.

## Stage 7 — Release qualification

Run the complete evaluation matrix, export/import tests, interrupted-session recovery, long-running tasks, and regression suite. Publish known limitations and rollback instructions.

## Required evaluation matrix

| Area | Metrics |
|---|---|
| Control | continue/done/dream/delegate accuracy; invalid action rate |
| Planning | task success; plan adherence; unnecessary steps |
| Dreaming | fact retention; pending-work retention; provenance accuracy |
| Memory | retrieval precision/recall; stale/conflicting memory handling |
| Recurrent state | long-horizon success; state size; reset/recovery correctness |
| Teammates | delegation precision; merge quality; conflict handling; cost |
| Tools | schema validity; authorization correctness; real execution success |
| Multimodal | task quality by modality; retention versus base model |
| General capability | benchmark regression and instruction-following retention |
| Systems | latency, throughput, peak memory, crash/recovery behavior |

## Experiment record template

Each experiment should have a unique ID and record:
- hypothesis;
- code commit and model/checkpoint hashes;
- dataset version and filtering rules;
- training configuration and random seed;
- evaluation configuration;
- baseline and candidate metrics;
- failure analysis;
- decision: accept, revise, or reject.
