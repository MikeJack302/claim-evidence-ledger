"""Deterministic claim-level provenance and quotation audits."""

from __future__ import annotations

from datetime import datetime
import re
import unicodedata
from typing import Any, Iterable

from .data import Claim, Policy, Source


def audit_claims(sources: Iterable[Source], claims: Iterable[Claim], policy: Policy, *, as_of: datetime) -> dict[str, Any]:
    source_list = list(sources)
    claim_list = list(claims)
    if not source_list or not claim_list:
        raise ValueError("sources and claims must not be empty")
    if as_of.tzinfo is None or as_of.utcoffset() is None:
        raise ValueError("as_of requires a timezone")
    policy.validate()
    if len({source.source_id for source in source_list}) != len(source_list):
        raise ValueError("sources contain duplicate IDs")
    if len({claim.claim_id for claim in claim_list}) != len(claim_list):
        raise ValueError("claims contain duplicate IDs")
    by_id = {source.source_id: source for source in source_list}
    rows, findings = [], []
    stale_count = valid_evidence_count = 0
    for claim in claim_list:
        valid_support, valid_contradict, evidence_rows = [], [], []
        for evidence in claim.evidence:
            source = by_id.get(evidence.source_id)
            if source is None:
                findings.append(_finding("citation.missing_source", "critical", claim.claim_id,
                                         f"Evidence references unknown source {evidence.source_id!r}."))
                evidence_rows.append({"source_id": evidence.source_id, "stance": evidence.stance,
                                      "quote_verified": False, "stale": None})
                continue
            normalized_quote = _normalize(evidence.quote)
            quote_too_short = len(normalized_quote) < policy.minimum_quote_chars
            if quote_too_short:
                findings.append(_finding("quotation.too_short", "high", claim.claim_id,
                                         f"Quote from {source.source_id!r} is shorter than the policy minimum."))
            quote_present = normalized_quote in _normalize(source.text)
            quote_verified = not quote_too_short and quote_present
            if not quote_present:
                findings.append(_finding("quotation.not_in_source", "high", claim.claim_id,
                                         f"Quoted evidence is not present in source {source.source_id!r}."))
            max_age = claim.max_age_days or policy.default_max_age_days
            age_days = (as_of - source.published_at).total_seconds() / 86400
            future = age_days < 0
            if future:
                findings.append(_finding("freshness.future_source", "high", claim.claim_id,
                                         f"Source {source.source_id!r} was published after the audit date."))
            future_capture = source.captured_at > as_of
            if future_capture:
                findings.append(_finding("freshness.future_capture", "high", claim.claim_id,
                                         f"Source {source.source_id!r} was captured after the audit date."))
            stale = age_days > max_age
            if quote_verified and not future and not future_capture:
                valid_evidence_count += 1
                stale_count += stale
            if stale:
                findings.append(_finding("freshness.stale_evidence", "medium", claim.claim_id,
                                         f"Source {source.source_id!r} is {age_days:.0f} days old; limit is {max_age}."))
            row = {"source_id": source.source_id, "stance": evidence.stance, "quote_verified": quote_verified,
                   "stale": stale, "tier": source.tier, "origin_id": source.origin_id,
                   "fingerprint": source.fingerprint, "url": source.url}
            evidence_rows.append(row)
            if quote_verified and not stale and not future and not future_capture and evidence.stance == "support":
                valid_support.append(source)
            if quote_verified and not stale and not future and not future_capture and evidence.stance == "contradict":
                valid_contradict.append(source)
        supported = bool(valid_support)
        contested = bool(valid_support and valid_contradict)
        origins = sorted({source.origin_id for source in valid_support})
        primary = any(source.tier == "primary" for source in valid_support)
        if not supported:
            findings.append(_finding("claim.unsupported", "critical" if claim.importance >= policy.high_importance else "high",
                                     claim.claim_id, "Claim has no fresh, quotation-verified supporting evidence."))
        if contested:
            findings.append(_finding("claim.contested", "high", claim.claim_id,
                                     "Claim has fresh supporting and contradicting evidence."))
        if claim.importance >= policy.high_importance and supported:
            if len(origins) < policy.independent_origins_for_high:
                findings.append(_finding("independence.insufficient", "high", claim.claim_id,
                                         f"High-importance claim has {len(origins)} independent origin(s); "
                                         f"requires {policy.independent_origins_for_high}."))
            if policy.require_primary_for_high and not primary:
                findings.append(_finding("source.primary_required", "high", claim.claim_id,
                                         "High-importance claim has no fresh primary-source support."))
        rows.append({"claim_id": claim.claim_id, "claim": claim.text, "importance": claim.importance,
                     "status": "contested" if contested else ("supported" if supported else "unsupported"),
                     "supporting_origins": origins, "has_primary": primary, "evidence": evidence_rows})
    total_weight = sum(claim.importance for claim in claim_list)
    supported_weight = sum(row["importance"] for row in rows if row["status"] == "supported")
    weighted_coverage = supported_weight / total_weight if total_weight else 0.0
    stale_rate = stale_count / valid_evidence_count if valid_evidence_count else 0.0
    failed_rules = []
    if weighted_coverage < policy.minimum_weighted_coverage:
        failed_rules.append("minimum_weighted_coverage")
    if stale_rate > policy.max_stale_evidence_rate:
        failed_rules.append("max_stale_evidence_rate")
    if any(item["severity"] in {"critical", "high"} for item in findings):
        failed_rules.append("blocking_findings")
    counts = {severity: sum(item["severity"] == severity for item in findings)
              for severity in ("critical", "high", "medium", "low")}
    return {"verdict": "FAIL" if failed_rules else "PASS", "as_of": as_of.isoformat(),
            "summary": {"claims": len(rows), "sources": len(source_list), "weighted_coverage": weighted_coverage,
                        "stale_evidence_rate": stale_rate, "supported": sum(row["status"] == "supported" for row in rows),
                        "contested": sum(row["status"] == "contested" for row in rows),
                        "unsupported": sum(row["status"] == "unsupported" for row in rows),
                        "findings": len(findings), "counts": counts, "failed_rules": failed_rules},
            "findings": findings, "claims": rows}


def _normalize(value: str) -> str:
    return re.sub(r"\s+", " ", unicodedata.normalize("NFKC", value).casefold()).strip()


def _finding(rule_id: str, severity: str, claim_id: str, message: str) -> dict[str, str]:
    return {"rule_id": rule_id, "severity": severity, "claim_id": claim_id, "message": message}
