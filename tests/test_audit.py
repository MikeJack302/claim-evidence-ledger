from datetime import datetime, timezone
import unittest

from evidenceledger.audit import audit_claims
from evidenceledger.data import Claim, Evidence, Policy, Source


NOW = datetime(2026, 8, 1, tzinfo=timezone.utc)


def src(identifier="s", *, text="The registered study found a meaningful improvement across four service centers.",
        origin="o", tier="primary", published=datetime(2026, 1, 1, tzinfo=timezone.utc)):
    return Source(identifier, "Title", f"https://example.test/{identifier}", "Publisher", origin, tier,
                  published, NOW, text)


def claim(evidence, *, importance=3, identifier="c", age=365):
    return Claim(identifier, "The service improved.", importance, age, tuple(evidence))


def rules(result):
    return {item["rule_id"] for item in result["findings"]}


class AuditTests(unittest.TestCase):
    def test_supported_claim_passes(self):
        one = src("one", origin="one")
        two = src("two", origin="two")
        quote = "The registered study found a meaningful improvement across four service centers."
        item = claim([Evidence("one","support",quote), Evidence("two","support",quote)], importance=5)
        result = audit_claims([one,two],[item],Policy(),as_of=NOW)
        self.assertEqual(result["verdict"], "PASS")

    def test_missing_quote_is_unsupported(self):
        result = audit_claims([src()],[claim([Evidence("s","support","This quote does not exist anywhere in the captured source document.")])],Policy(),as_of=NOW)
        self.assertIn("quotation.not_in_source", rules(result))
        self.assertIn("claim.unsupported", rules(result))

    def test_short_quote_rejected(self):
        result = audit_claims([src()],[claim([Evidence("s","support","study")])],Policy(),as_of=NOW)
        self.assertIn("quotation.too_short", rules(result))
        self.assertNotIn("quotation.not_in_source", rules(result))

    def test_stale_support_is_not_coverage(self):
        old = src(published=datetime(2020,1,1,tzinfo=timezone.utc))
        item = claim([Evidence("s","support","The registered study found a meaningful improvement across four service centers.")])
        result = audit_claims([old],[item],Policy(),as_of=NOW)
        self.assertEqual(result["summary"]["weighted_coverage"], 0)

    def test_future_source_rejected(self):
        future = src(published=datetime(2026,9,1,tzinfo=timezone.utc))
        item = claim([Evidence("s","support","The registered study found a meaningful improvement across four service centers.")])
        self.assertIn("freshness.future_source", rules(audit_claims([future],[item],Policy(),as_of=NOW)))

    def test_future_capture_rejected(self):
        source = Source("s", "Title", "https://example.test/s", "Publisher", "o", "primary",
                        datetime(2026, 1, 1, tzinfo=timezone.utc),
                        datetime(2026, 8, 2, tzinfo=timezone.utc),
                        "The registered study found a meaningful improvement across four service centers.")
        item = claim([Evidence("s", "support", "The registered study found a meaningful improvement across four service centers.")])
        result = audit_claims([source], [item], Policy(), as_of=NOW)
        self.assertIn("freshness.future_capture", rules(result))
        self.assertEqual(result["summary"]["weighted_coverage"], 0)

    def test_contested_claim_not_counted_in_coverage(self):
        support = src("a", text="The study reports that the service improved across all observed locations.")
        oppose = src("b", text="The audit reports that the service did not improve across observed locations.")
        item = claim([Evidence("a","support","The study reports that the service improved across all observed locations."),
                      Evidence("b","contradict","The audit reports that the service did not improve across observed locations.")])
        result = audit_claims([support,oppose],[item],Policy(),as_of=NOW)
        self.assertEqual(result["claims"][0]["status"], "contested")
        self.assertEqual(result["summary"]["weighted_coverage"], 0)

    def test_high_claim_requires_independence(self):
        item = claim([Evidence("s","support","The registered study found a meaningful improvement across four service centers.")], importance=5)
        self.assertIn("independence.insufficient", rules(audit_claims([src()],[item],Policy(),as_of=NOW)))

    def test_missing_source_detected(self):
        item = claim([Evidence("missing","support","A fabricated source allegedly provides this detailed supporting quotation.")])
        self.assertIn("citation.missing_source", rules(audit_claims([src()],[item],Policy(),as_of=NOW)))

    def test_direct_invalid_policy_rejected(self):
        with self.assertRaisesRegex(ValueError, "minimum_weighted"):
            audit_claims([src()], [claim([])], Policy(minimum_weighted_coverage=2), as_of=NOW)

    def test_duplicate_ids_rejected(self):
        with self.assertRaisesRegex(ValueError, "duplicate"):
            audit_claims([src(), src()], [claim([])], Policy(), as_of=NOW)


if __name__ == "__main__":
    unittest.main()
