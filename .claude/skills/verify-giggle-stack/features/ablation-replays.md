# Ablation replays

## Sub-features

The ablation eval contains deterministic T1 and T2 probes and their regression suites. They replay hook behavior and do not call a model.

## How to get to it (user POV)

Run the verification command from the repository root.

## Driving it with Python unittest

The verifier runs `probe_t1.py`, `regress_t1.py`, `probe_t2.py`, and `regress_t2.py` with the current hook path in `HOOK`.

## Gotchas

Do not run judge scripts or make model calls. The replay checks use only the local hook and recorded fixtures.
