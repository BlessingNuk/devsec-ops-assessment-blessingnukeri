import json
import subprocess


def trivy_scanner(target_path):
    command = [
        "trivy",
        "fs",
        "--scanners",
        "vuln",
        "--format",
        "json",
        target_path
    ]
    result = subprocess.run(
        command,
        capture_output=True,
        text=True,
        timeout=300
    )

    if result.returncode != 0:
        return {
            "scanner": "trivy",
            "status": "error",
            "error": result.stderr
        }

    report = json.loads(result.stdout)

    # each Result is one scanned file (e.g. package-lock.json) with its own list of vulnerabilities
    findings = []
    for target in report.get("Results", []):
        findings.extend(target.get("Vulnerabilities") or [])

    return {
        "scanner": "trivy",
        "status": "completed",
        "findings": findings
    }
