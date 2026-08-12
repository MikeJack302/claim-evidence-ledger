# Claim Evidence Ledger

[![CI](https://github.com/MikeJack302/claim-evidence-ledger/actions/workflows/ci.yml/badge.svg)](https://github.com/MikeJack302/claim-evidence-ledger/actions/workflows/ci.yml)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-3776ab)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/license-MIT-22c55e)](LICENSE)

An offline, dependency-free release gate for claim-level citation provenance. It answers questions a bibliography alone cannot:

- Does every evidence reference resolve to a captured source record?
- Is the quoted passage actually present in that captured text?
- Is the evidence fresh enough for this claim and audit date?
- Do high-importance claims have independent origins and primary-source support?
- Does fresh contradictory evidence make a claim contested?

The result is a deterministic JSON decision and a self-contained HTML report suitable for CI artifacts.

## Why this exists

Citation quality is not one problem. A 2026 ACL survey separates citation, quotation, and attribution verification, while recent systems such as [DeepSciVerify](https://arxiv.org/abs/2605.27710), [PaperTrail](https://arxiv.org/abs/2602.21045), and [CiteCheck](https://arxiv.org/abs/2605.27700) focus on claim-level evidence, provenance, and fabricated metadata. The [ACL 2026 statement on hallucinated references](https://2026.aclweb.org/acl_statement/) shows why missing-source checks also belong in the publication path. See the [survey](https://aclanthology.org/2026.acl-long.1430/) for the broader research landscape.

Claim Evidence Ledger turns those concerns into small, inspectable policy checks that run without an API key, model call, database, or network connection.

## Quick start

```powershell
git clone https://github.com/MikeJack302/claim-evidence-ledger.git
cd claim-evidence-ledger
py -m pip install .
claim-evidence-ledger examples/sources.jsonl examples/claims.jsonl `
  --policy examples/policy.json `
  --as-of 2026-08-01T00:00:00Z `
  --json-output audit.json `
  --output evidence-report.html `
  --no-fail
```

Linux and WSL2:

```bash
python3 -m pip install .
claim-evidence-ledger examples/sources.jsonl examples/claims.jsonl \
  --policy examples/policy.json \
  --as-of 2026-08-01T00:00:00Z \
  --json-output audit.json \
  --output evidence-report.html \
  --no-fail
```

The bundled deliberately-broken example produces `FAIL`, 37.5% weighted coverage, and findings for the important failure modes. Remove `--no-fail` in CI: a failed audit then exits with code `2`.

## Data model

Inputs are UTF-8. Sources and claims use one JSON object per line so generated records can be streamed and reviewed cleanly.

### Source record

```json
{"id":"study-a","title":"Registered evaluation","url":"https://example.org/study","publisher":"Example Lab","origin_id":"trial-2026-a","tier":"primary","published_at":"2026-04-10T00:00:00Z","captured_at":"2026-04-11T00:00:00Z","text":"The complete captured source text goes here."}
```

`origin_id` identifies the underlying reporting origin, not the web page. Syndicated copies of one wire story must share an origin, so they cannot masquerade as independent corroboration. The report records a SHA-256 fingerprint of each captured text.

### Claim record

```json
{"id":"claim-a","text":"Resolution time improved.","importance":5,"max_age_days":365,"evidence":[{"source_id":"study-a","stance":"support","quote":"The exact supporting passage copied from the captured source text."}]}
```

`stance` is `support`, `contradict`, or `context`. Importance is an integer from 1 to 5 and determines weighted coverage and high-importance policy checks.

### Policy

```json
{
  "minimum_weighted_coverage": 0.85,
  "high_importance": 4,
  "independent_origins_for_high": 2,
  "require_primary_for_high": true,
  "default_max_age_days": 730,
  "max_stale_evidence_rate": 0.10,
  "minimum_quote_chars": 20
}
```

All timestamps must include a timezone. A source published or captured after `--as-of` cannot support that audit. A stale, missing, mismatched, or too-short quote also cannot contribute support. Claims with both valid support and valid contradiction are `contested` and excluded from weighted coverage.

## CI usage

```yaml
- name: Audit release claims
  run: >-
    claim-evidence-ledger sources.jsonl claims.jsonl
    --policy evidence-policy.json
    --as-of 2026-08-01T00:00:00Z
    --json-output audit.json
    --output evidence-report.html
```

Exit codes:

| Code | Meaning |
| ---: | --- |
| `0` | Audit passed, or `--no-fail` was supplied |
| `2` | Audit completed and policy failed |
| argparse error | Input, schema, timestamp, or file error |

## Trust boundary

This is a structural and provenance ledger, not a truth oracle.

- It verifies that evidence IDs resolve inside the supplied ledger and that normalized quoted text occurs in the supplied captured text. It does **not** fetch URLs or prove that a publication exists.
- It does **not** infer whether a quote semantically entails a claim. The stance must come from a human review or a separate verifier.
- It cannot prove that two `origin_id` values are truly independent; the producer must assign them honestly.
- It fingerprints captured text but does not archive or cryptographically timestamp the original publication.
- Unicode NFKC normalization, case folding, and whitespace folding make quotation checks robust, but they intentionally do not perform fuzzy matching.

These limits keep the core deterministic and reviewable. Put live URL validation, archival retrieval, or semantic verification upstream, then use this tool as the final evidence gate.

## Development

```bash
python -m unittest discover -s tests -v
python -m compileall -q evidenceledger
```

The project supports Python 3.11+ on Windows, Linux, and WSL2. See [CONTRIBUTING.md](CONTRIBUTING.md) and [SECURITY.md](SECURITY.md).
