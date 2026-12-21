# Continuum 3

Research and prototype workspace for **Continuum 3 Native**: moving stable agent-control behaviors into the model while reducing the external runtime to the smallest reliable execution kernel.

## Project direction

**The model owns intelligence; the runtime owns execution.**

Continuum should learn planning, continuation/completion decisions, Dreaming policy, memory prioritization, delegation, and tool selection. A minimal runtime remains responsible for durable storage, permissions, external tool execution, and scheduling actual parallel processes.

This repository is the source of truth for research notes, architecture decisions, experiments, and reference prototypes. It is not yet a production implementation.

## Repository map

- `docs/architecture.md` — target architecture, component boundaries, and invariants.
- `research/README.md` — research questions, evidence ledger, and reading list.
- `experiments/roadmap.md` — staged training and evaluation plan.
- `prototypes/python/` — small, testable reference implementations.
- `tests/` — prototype tests.

## Status

**Stage:** research baseline and interface prototyping.

No model weights have been modified. No claim is made that recurrent state, native MoE routing, or multimodal Continuum training is implemented yet. Those require explicit architecture and training work.

## Non-goals

- Pretending model weights can execute tools or persist data after process termination.
- Replacing Gemma 4 multimodal pathways with a text-only training path.
- Removing the existing harness before the native path passes parity and regression tests.
- Treating generated tool results as real execution results.

## Development principles

1. Preserve the Recursive/Gemma 4 foundation and its multimodal capabilities.
2. Start with behavior-level SFT/LoRA experiments before invasive architecture changes.
3. Keep model policy, runtime execution, and durable storage as separate interfaces.
4. Record hypotheses, baselines, ablations, and negative results.
5. Make every migration reversible until acceptance gates pass.
