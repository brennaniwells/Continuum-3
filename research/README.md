# Research Ledger

## Research objective

Determine which Continuum 3 behaviors can be reliably internalized into model weights or architecture, which require external runtime services, and what training and evaluation evidence is needed before adoption.

## Research documents

- [Continuum Harness and Model-Native Architecture Research](continuum-harness-native/README.md) — synthesis of the original Continuum harness, preserved Continuum-1 scaffold, model-native training and architecture directions, runtime boundary, related research, and staged migration plan.

## Working conclusions

| Capability | Likely model-native? | Runtime still needed? |
|---|---|---|
| Planning patterns and stable policies | Yes, via SFT/preference training | For execution and dynamic context |
| Continue / done / Dreaming decisions | Yes, via control-policy training | To validate and enact transitions |
| Tool selection and known schemas | Partially/yes for a fixed catalog | Yes for discovery, permission, execution, live results |
| Working memory across steps | Yes, with recurrent/stateful architecture | State transfer and lifecycle management |
| Cross-session durable memory | Retrieval policy can be learned | Yes, for storage and retrieval |
| Teammate delegation policy | Yes | Yes, for actual process scheduling |
| MoE specialization | Potentially | Routing implementation in model/runtime |
| Live web, filesystem, APIs, sensors | No, not from weights alone | Yes |

## Research caveats

- Fine-tuning can teach behavior; it does not by itself add recurrence, persistent storage, tool execution, or parallel processes.
- Recurrent hidden state is not automatically durable across process restarts.
- Latent tool simulation is task-specific and is not equivalent to executing arbitrary tools.
- MoE is an architectural option, not an automatic improvement. Measure quality, memory, latency, and training cost.
- Preserve multimodal pathways and test them explicitly.
- Treat all paper summaries as hypotheses until methods, code, and results are independently checked.

## Initial reading list

These references were surfaced during the initial research pass. Verify publication status, methods, and implementation availability before treating them as engineering dependencies.

1. **Internalizing Tool Knowledge in Small Language Models via QLoRA Fine-Tuning** — https://arxiv.org/html/2605.17774v1  
   Research question: can a fixed tool catalog and tool-use patterns be learned into model parameters, reducing prompt overhead? Investigate generalization, tool updates, and capability retention.

2. **Multimodal Latent Reasoning via Predictive Embeddings (PEARL)** — https://arxiv.org/html/2604.08065v2  
   Research question: under what constrained task conditions can tool trajectories be represented and predicted in latent space? Do not assume this supports arbitrary external tools.

3. **The Recurrent Transformer: Greater Effective Depth and Efficient Decoding** — https://arxiv.org/abs/2604.21215  
   Research question: recurrent computation, effective depth, decoding cost, and compatibility with the target model family.

4. **Latent Recurrent Transformer: Architecture Exploration, Training Strategies, and Scaling Behavior** — https://aclanthology.org/2026.findings-emnlp.2281/  
   Research question: stateful latent recurrence, training stability, scaling, and inference integration.

## Evidence ledger template

For every source or experiment, record:
- exact claim being evaluated;
- source and publication/version date;
- method and model configuration;
- dataset and evaluation protocol;
- quantitative results and uncertainty;
- code/checkpoint availability;
- limitations and replication status;
- implications for Continuum 3.

## Priority research questions

1. What is the lowest-risk route to teach control behavior without damaging Recursive's base capabilities?
2. Which recurrent-state approach can be integrated into the selected Gemma 4 inference backend?
3. How should multimodal evidence be represented in compact resumable state?
4. Does native MoE routing outperform dense + LoRA/adapters at the target parameter and memory budget?
5. How should Dreaming be trained to preserve provenance and unfinished work?
6. What is the minimum runtime needed for durable storage, permissions, tools, and teammate execution?
