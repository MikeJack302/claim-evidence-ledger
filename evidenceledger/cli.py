"""Command-line interface."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

from .audit import audit_claims
from .data import load_claims, load_policy, load_sources, parse_time
from .report import write_html


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="claim-evidence-ledger", description="Audit claim-level citation evidence.")
    parser.add_argument("sources", type=Path)
    parser.add_argument("claims", type=Path)
    parser.add_argument("--policy", type=Path, required=True)
    parser.add_argument("--as-of", required=True)
    parser.add_argument("-o", "--output", type=Path, default=Path("evidence-report.html"))
    parser.add_argument("--json-output", type=Path)
    parser.add_argument("--no-fail", action="store_true")
    parser.add_argument("--version", action="version", version="claim-evidence-ledger 0.1.0")
    args = parser.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="backslashreplace")
    try:
        result = audit_claims(load_sources(args.sources), load_claims(args.claims), load_policy(args.policy),
                              as_of=parse_time(args.as_of, "as_of"))
        report = write_html(result, args.output).resolve()
        if args.json_output:
            args.json_output.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"{result['verdict']} | coverage={result['summary']['weighted_coverage']:.1%} | findings={result['summary']['findings']} | report={report}")
        return 0 if args.no_fail or result["verdict"] == "PASS" else 2
    except (OSError, ValueError, TypeError, json.JSONDecodeError) as exc:
        parser.error(str(exc))
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
