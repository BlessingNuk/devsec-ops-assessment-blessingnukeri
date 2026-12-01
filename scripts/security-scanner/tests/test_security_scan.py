import unittest
from security_scan import check_results


def scan(status="completed", findings=None):
    return {"status": status, "findings": findings or []}


class TestSecurityScan(unittest.TestCase):

    def test_no_findings_passes(self):
        results = {
            "semgrep": scan(),
            "trivy": scan(),
            "gitleaks": scan()
        }

        self.assertEqual(check_results(results), "PASS")

    def test_findings_fail(self):
        results = {
            "semgrep": scan(findings=[{"message": "Test vulnerability"}]),
            "trivy": scan(),
            "gitleaks": scan()
        }

        self.assertEqual(check_results(results), "FAIL")

    def test_scanner_error_fails(self):
        results = {
            "semgrep": scan(),
            "trivy": {"status": "error", "error": "429 Too Many Requests"},
            "gitleaks": scan()
        }

        self.assertEqual(check_results(results), "FAIL")


if __name__ == "__main__":
    unittest.main()
