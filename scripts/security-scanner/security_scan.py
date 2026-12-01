
import argparse
import json
import sys

from scanners.semgrep_scanner import semgrep_scanner
from scanners.trivy_scanner import trivy_scanner
from scanners.gitleaks_scanner import gitleaks_scanner


def run_scans(target_path):

    results = {}

    scanners = {
        "semgrep": semgrep_scanner,
        "trivy": trivy_scanner,
        "gitleaks": gitleaks_scanner
    }

    for name, scanner in scanners.items():
        try:
            results[name] = scanner(target_path)
        except Exception as error:
            results[name] = {
                "scanner": name,
                "status": "error",
                "error": str(error),
                "findings": []
            }

    return results


def check_results(results):

    for scanner in results.values():
        if scanner.get("status") != "completed" or scanner.get("findings"):
            return "FAIL"

    return "PASS"


def main():

    parser = argparse.ArgumentParser()
    parser.add_argument("--path", required=True, help="Application directory to scan")
    parser.add_argument("--format", choices=["text", "json"], default="text")

    args = parser.parse_args()

    results = run_scans(args.path)
    results["status"] = check_results(results)

    if args.format == "json":
        print(json.dumps(results, indent=4))
    else:
        print(f"Security scan status: {results['status']}")

    return 1 if results["status"] == "FAIL" else 0


if __name__ == "__main__":
    sys.exit(main())
