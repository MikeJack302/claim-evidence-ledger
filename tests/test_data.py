import unittest

from evidenceledger.data import Claim, Policy, Source


def source(**changes):
    value = {"id":"s","title":"Title","url":"https://example.test/a","publisher":"P","origin_id":"o",
             "tier":"primary","published_at":"2026-01-01T00:00:00Z","captured_at":"2026-01-02T00:00:00Z",
             "text":"A sufficiently long source passage for evidence testing."}
    value.update(changes)
    return Source.from_dict(value, "source")


class DataTests(unittest.TestCase):
    def test_source_rejects_bad_url(self):
        with self.assertRaisesRegex(ValueError, "HTTP"):
            source(url="file:///secret")

    def test_source_requires_timezone(self):
        with self.assertRaisesRegex(ValueError, "timezone"):
            source(published_at="2026-01-01")

    def test_capture_cannot_precede_publication(self):
        with self.assertRaisesRegex(ValueError, "precedes"):
            source(captured_at="2025-01-01T00:00:00Z")

    def test_duplicate_evidence_pair_rejected(self):
        evidence = {"source_id":"s","stance":"support","quote":"A sufficiently long quote from the source."}
        with self.assertRaisesRegex(ValueError, "duplicate"):
            Claim.from_dict({"id":"c","text":"Claim","importance":3,"evidence":[evidence,evidence]}, "claim")

    def test_policy_rejects_string_rate(self):
        with self.assertRaisesRegex(ValueError, "minimum_weighted"):
            Policy.from_dict({"minimum_weighted_coverage":"high"})


if __name__ == "__main__":
    unittest.main()
