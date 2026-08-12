from pathlib import Path
import tempfile
import unittest

from evidenceledger.report import write_html


class ReportTests(unittest.TestCase):
    def test_untrusted_values_are_escaped(self):
        result = {
            "verdict": "FAIL",
            "summary": {"weighted_coverage": 0, "supported": 0, "contested": 0, "unsupported": 1},
            "claims": [{"claim_id": "<script>alert(1)</script>", "importance": 5, "status": "unsupported",
                        "supporting_origins": ["<origin>"], "has_primary": False}],
            "findings": [{"severity": "high", "rule_id": "x", "claim_id": "c", "message": "<img src=x>"}],
        }
        with tempfile.TemporaryDirectory() as directory:
            destination = Path(directory) / "report.html"
            write_html(result, destination)
            html = destination.read_text(encoding="utf-8")
        self.assertNotIn("<script>alert(1)</script>", html)
        self.assertIn("&lt;origin&gt;", html)
        self.assertIn("&lt;img src=x&gt;", html)


if __name__ == "__main__":
    unittest.main()
