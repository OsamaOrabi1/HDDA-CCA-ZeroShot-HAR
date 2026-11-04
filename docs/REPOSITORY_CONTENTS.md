# Repository contents and result snapshot

The repository includes the project proposal, all implementation code, tests,
documentation and execution plan, the executed preparation notebook, frozen
description vectors, the prepared 378-feature table, window metadata, provenance
manifests, and the recorded synthetic validation evidence.

`artifacts/results_snapshot.zip` preserves the real experiment records that existed
when the repository was prepared. Its adjacent manifest records the capture times,
member hashes, member counts and archive SHA256. The archive has passed ZIP CRC
verification. This is an **incomplete experiment snapshot**, not a final report:
at inspection the run contained H1, observed transfer and a partially completed
shuffled null; it had no summary/report or participant robustness outputs.

Extract this ZIP into the project root to restore its `results/...` records. Keep
it as evidence even if the current machine's `results/` later advances. Resuming
requires matching the original code, configuration, numerical-library/Python
versions and input identities in `results/full/run.json`. Paths are also part of
that identity, so moving the snapshot to a different checkout does not guarantee
automatic resumption. Start a new run/output folder on another machine unless
compatibility is established; do not bypass the identity checks.

Raw PAMAP2 (~1.73 GB), downloaded model caches, the local virtual environment,
temporary files and the changing `results/` tree are excluded from ordinary Git.
Raw files can be reacquired with `scripts/prepare.py download`; features can be
rebuilt with `scripts/prepare.py features`. The prepared feature NPZ and frozen
vectors are already tracked, so reproducing the numerical study does not require
redownloading raw data or encoder weights.

The repository also retains earlier synthetic validation runs as historical test
evidence. The latest recorded verification is identified by
`validation/verification.json`. Synthetic scores must never be used as PAMAP2
findings.
