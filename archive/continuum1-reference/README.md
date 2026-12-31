# Preserved Continuum-1 Runtime Scaffold

This directory preserves the Continuum-1 runtime/scaffold components copied from
`brennaniwells/Forge-persistent/continuum1` on the `main` branch.

These files are retained as a reference implementation. They are not a complete
agent harness: checkpoint persistence and state handoff are implemented, but
`CheckpointStore.handoff()` only writes the next-instance checkpoint and does
not launch or schedule another process. Planning, Perseverance, and Dreaming
control heads/compressors are not trained or implemented here. The MLX recurrent
bridge is not connected to a base-model forward pass.

## Files

- `config.py`: validated Continuum-1 architecture configuration.
- `state.py`: validated, versioned task state.
- `handoff.py`: atomic, SHA-256-verified checkpoint storage and handoff record.
- `recurrent.py`: optional MLX recurrent residual block.
- `builder.py`: checkpoint inspection and experimental scaffold generation.

No existing Continuum-3 files were overwritten. This is a preservation copy;
future native runtime work should be developed separately and parity-tested
against this reference before any replacement.
