# Python reference prototype

This prototype defines a small, dependency-free interface for the Continuum runtime boundary.

It currently demonstrates:
- parsing the existing perseverance request shape;
- validating continue/done/dream decisions;
- representing canonical task state;
- rejecting unsafe checkpoint loss;
- mapping a model decision to a runtime instruction.

It does **not** load a model, execute tools, persist data to disk, run teammates, implement recurrence, or provide a production security boundary.

## Run

From the repository root (Python 3.9+, no dependencies):

```bash
make check                                   # tests + demo
python -m unittest discover -s tests -t . -v # tests only
python -m prototypes.python.demo             # demo only
```

## Files

- `continuum_kernel.py` — the kernel: enums, dataclasses, validators, `apply_decision`.
- `demo.py` — runnable walkthrough of the kernel's checks.
