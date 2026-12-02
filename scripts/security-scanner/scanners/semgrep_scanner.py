import json
import subprocess

def semgrep_scanner(target_path):
    command = [
        "semgrep",
        "scan",
        "--config", "p/default",
        "--metrics=off",
        "--json",
        "--quiet",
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
            "scanner": "semgrep",
            "status": "error",
            "error": result.stderr
        }

    report = json.loads(result.stdout)
    
    return {
        "scanner": "semgrep",
        "status": "completed",
        "findings": report.get("results", []),
        "errors": report.get("errors", [])
    }