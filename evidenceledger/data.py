"""Strict source, claim, evidence, and policy models."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
import hashlib
import json
from pathlib import Path
from typing import Any
from urllib.parse import urlparse


@dataclass(frozen=True)
class Source:
    source_id: str
    title: str
    url: str
    publisher: str
    origin_id: str
    tier: str
    published_at: datetime
    captured_at: datetime
    text: str

    @property
    def fingerprint(self) -> str:
        return "sha256:" + hashlib.sha256(self.text.encode("utf-8")).hexdigest()

    @classmethod
    def from_dict(cls, value: dict[str, Any], location: str) -> "Source":
        expected = {"id", "title", "url", "publisher", "origin_id", "tier", "published_at", "captured_at", "text"}
        _keys(value, expected, location)
        url = _text(value["url"], f"{location}.url")
        parsed = urlparse(url)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            raise ValueError(f"{location}.url must be an HTTP(S) URL")
        tier = _text(value["tier"], f"{location}.tier")
        if tier not in {"primary", "secondary"}:
            raise ValueError(f"{location}.tier must be primary or secondary")
        published = parse_time(value["published_at"], f"{location}.published_at")
        captured = parse_time(value["captured_at"], f"{location}.captured_at")
        if captured < published:
            raise ValueError(f"{location}: captured_at precedes published_at")
        return cls(_text(value["id"], f"{location}.id"), _text(value["title"], f"{location}.title"), url,
                   _text(value["publisher"], f"{location}.publisher"), _text(value["origin_id"], f"{location}.origin_id"),
                   tier, published, captured, _text(value["text"], f"{location}.text"))


@dataclass(frozen=True)
class Evidence:
    source_id: str
    stance: str
    quote: str

    @classmethod
    def from_dict(cls, value: Any, location: str) -> "Evidence":
        if not isinstance(value, dict):
            raise ValueError(f"{location} must be an object")
        _keys(value, {"source_id", "stance", "quote"}, location)
        stance = _text(value["stance"], f"{location}.stance")
        if stance not in {"support", "contradict", "context"}:
            raise ValueError(f"{location}.stance is invalid")
        return cls(_text(value["source_id"], f"{location}.source_id"), stance, _text(value["quote"], f"{location}.quote"))


@dataclass(frozen=True)
class Claim:
    claim_id: str
    text: str
    importance: int
    max_age_days: int | None
    evidence: tuple[Evidence, ...]

    @classmethod
    def from_dict(cls, value: dict[str, Any], location: str) -> "Claim":
        allowed = {"id", "text", "importance", "max_age_days", "evidence"}
        unknown = sorted(set(value) - allowed)
        missing = sorted({"id", "text", "importance", "evidence"} - set(value))
        if missing or unknown:
            raise ValueError(f"{location}: missing={missing} unknown={unknown}")
        importance = value["importance"]
        if type(importance) is not int or not 1 <= importance <= 5:
            raise ValueError(f"{location}.importance must be an integer in [1, 5]")
        max_age = value.get("max_age_days")
        if max_age is not None and (type(max_age) is not int or max_age < 1):
            raise ValueError(f"{location}.max_age_days must be a positive integer")
        raw_evidence = value["evidence"]
        if not isinstance(raw_evidence, list):
            raise ValueError(f"{location}.evidence must be a list")
        evidence = tuple(Evidence.from_dict(item, f"{location}.evidence[{index}]") for index, item in enumerate(raw_evidence))
        evidence_keys = [(item.source_id, item.stance) for item in evidence]
        if len(evidence_keys) != len(set(evidence_keys)):
            raise ValueError(f"{location}.evidence contains duplicate source/stance pairs")
        return cls(_text(value["id"], f"{location}.id"), _text(value["text"], f"{location}.text"),
                   importance, max_age, evidence)


@dataclass(frozen=True)
class Policy:
    minimum_weighted_coverage: float = 0.90
    high_importance: int = 4
    independent_origins_for_high: int = 2
    require_primary_for_high: bool = True
    default_max_age_days: int = 365
    max_stale_evidence_rate: float = 0.10
    minimum_quote_chars: int = 20

    def validate(self) -> None:
        for name in ("minimum_weighted_coverage", "max_stale_evidence_rate"):
            rate = getattr(self, name)
            if type(rate) not in (int, float) or not 0 <= rate <= 1:
                raise ValueError(f"policy.{name} must be in [0, 1]")
        if type(self.high_importance) is not int or not 1 <= self.high_importance <= 5:
            raise ValueError("policy.high_importance must be in [1, 5]")
        if type(self.independent_origins_for_high) is not int or self.independent_origins_for_high < 1:
            raise ValueError("policy.independent_origins_for_high must be positive")
        if type(self.require_primary_for_high) is not bool:
            raise ValueError("policy.require_primary_for_high must be boolean")
        if type(self.default_max_age_days) is not int or self.default_max_age_days < 1:
            raise ValueError("policy.default_max_age_days must be positive")
        if type(self.minimum_quote_chars) is not int or self.minimum_quote_chars < 1:
            raise ValueError("policy.minimum_quote_chars must be positive")

    @classmethod
    def from_dict(cls, value: dict[str, Any]) -> "Policy":
        unknown = sorted(set(value) - set(cls.__dataclass_fields__))
        if unknown:
            raise ValueError("policy: unknown fields: " + ", ".join(unknown))
        try:
            result = cls(**value)
        except TypeError as exc:
            raise ValueError(f"policy: {exc}") from exc
        result.validate()
        return result


def load_sources(path: str | Path) -> list[Source]:
    return _load(path, lambda value, location: Source.from_dict(value, location))


def load_claims(path: str | Path) -> list[Claim]:
    return _load(path, lambda value, location: Claim.from_dict(value, location))


def load_policy(path: str | Path) -> Policy:
    value = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError("policy must be an object")
    return Policy.from_dict(value)


def parse_time(value: Any, name: str) -> datetime:
    if not isinstance(value, str):
        raise ValueError(f"{name} must be an ISO timestamp")
    try:
        result = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError(f"{name} is invalid") from exc
    if result.tzinfo is None or result.utcoffset() is None:
        raise ValueError(f"{name} requires a timezone")
    return result


def _load(path: str | Path, parser):
    items = []
    for line, raw in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), 1):
        if not raw.strip():
            continue
        try:
            value = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise ValueError(f"{path}:{line}: invalid JSON: {exc.msg}") from exc
        if not isinstance(value, dict):
            raise ValueError(f"{path}:{line} must be an object")
        items.append(parser(value, f"{path}:{line}"))
    if not items:
        raise ValueError(f"{path}: no records")
    ids = [getattr(item, "source_id", getattr(item, "claim_id", None)) for item in items]
    if len(ids) != len(set(ids)):
        raise ValueError(f"{path}: duplicate IDs")
    return items


def _keys(value: dict[str, Any], expected: set[str], location: str) -> None:
    if set(value) != expected:
        raise ValueError(f"{location}: missing={sorted(expected - set(value))} unknown={sorted(set(value) - expected)}")


def _text(value: Any, name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} must be a non-empty string")
    return value.strip()
