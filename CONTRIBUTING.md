# Contributing

Thanks for improving Claim Evidence Ledger.

1. Open an issue describing the policy or false-positive/false-negative case.
2. Add a focused regression test under `tests/`.
3. Keep the runtime dependency-free unless a dependency has a compelling auditability benefit.
4. Run `python -m unittest discover -s tests -v` and `python -m compileall -q evidenceledger`.
5. Submit a pull request explaining the behavior change and compatibility impact.

Policy rules must remain deterministic. Changes that add fuzzy or model-based judgments should be implemented as an optional upstream verifier rather than silently changing the meaning of exact quotation verification.
