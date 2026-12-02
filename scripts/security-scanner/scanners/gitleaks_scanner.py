import json
import subprocess


def gitleaks_scanner(target_path):
    command = [
        "gitleaks",
        "detect",
        "--source",
        target_path,
        "--report-format",
        "json",
        "--report-path",
        "-",
        "--exit-code",
        "0",
        "--no-git"
    ]

    result = subprocess.run(
        command,
        capture_output=True,
        text=True,
        timeout=300
    )

    if result.returncode != 0:
        return {
            "scanner": "gitleaks",
            "status": "error",
            "error": result.stderr
        }

    findings = json.loads(result.stdout) if result.stdout.strip() else []

    # never keep the secret itself in the report
    for finding in findings:
        finding.pop("Secret", None)
        finding.pop("Match", None)

    return {
        "scanner": "gitleaks",
        "status": "completed",
        "findings": findings
    }
