# Block 1: Security Automation – Multi-Scanner Orchestrator

## Objective

A script that runs three security scanners on a folder and gives one pass or fail result. It provides a single entry point for running multiple security tools.

| Scanner | What it checks |
|---|---|
| [semgrep](https://semgrep.dev) | Provides static code analysis to identify insecure coding patterns and potential vulnerabilities. |
| [gitleaks](https://github.com/gitleaks/gitleaks) | Focuses on detecting exposed credentials and secrets in source code and Git repositories. |
| [trivy](https://trivy.dev) | Identifies vulnerabilities in application dependencies and other supported components. |

## Requirements

- Python 3 (no extra packages)
- `semgrep`, `gitleaks` and `trivy` on your `PATH`

## Usage

Run these from the repository root.

```
python3 scripts/security-scanner/security_scan.py --path application/country-flags-app-main
python3 scripts/security-scanner/security_scan.py --path application/country-service-main --format json
```

| Option | Description |
|---|---|
| `--path` | Folder to scan. Required. |
| `--format` | `text` (default) prints only the final status. `json` prints the full result, including every finding. |

To find out why a scan failed, use `--format json`.

## Example output

Text format:

```
Security scan status: FAIL
```

JSON format (shortened):

```json
{
    "semgrep":  { "scanner": "semgrep",  "status": "completed", "findings": [], "errors": [] },
    "trivy":    { "scanner": "trivy",    "status": "completed", "findings": [ ... ] },
    "gitleaks": { "scanner": "gitleaks", "status": "completed", "findings": [] },
    "status": "FAIL"
}
```

## Exit codes

| Code | Meaning |
|---|---|
| `0` | PASS. Every scanner finished and found nothing. |
| `1` | FAIL. A scanner found something, or a scanner did not finish. |
| `2` | Bad arguments, for example a missing `--path`. |

A pipeline can use the exit code to stop a build.

## Design decisions

- **A scanner that does not finish counts as a failure.** If a tool is missing, times out (after 5 minutes), exits with an error or returns bad output, the result is FAIL. A crashed scanner must never look like a clean scan. This includes a `--path` that does not exist.
- **The result never contains secret values.** The script removes the `Secret` and `Match` fields from gitleaks findings.
- **One file per scanner.** To add a scanner, create `scanners/<name>_scanner.py` that returns `status` and `findings`, then add it to `scanners` in `run_scans` in `security_scan.py`.
- **Semgrep runs with `--metrics=off`.** Semgrep does not send usage data.
- **Trivy runs with `--scanners vuln`.** Gitleaks already covers secrets.

## Run the tests

```
cd scripts/security-scanner
python3 -m unittest discover tests
```

| Test | Checks |
|---|---|
| `test_no_findings_passes` | Clean scanners give PASS. |
| `test_findings_fail` | One finding gives FAIL. |
| `test_scanner_error_fails` | A scanner that did not finish gives FAIL. |

## Known limitations

- **Any finding fails the scan.** There is no severity threshold and no warning level. The frontend always fails because it has known dependency vulnerabilities.
- **Text format shows only the status.** Use `--format json` to see which scanner found what.
- **Trivy can fail on a rate limit.** For Maven projects, trivy downloads metadata from Maven Central, which can answer `429 Too Many Requests`. The script reports this as a scan that did not finish.
- **Gitleaks scans current files only.** It runs with `--no-git`, so it does not look through git history.
- **The script is named `security_scan.py`, not `security-scan.py`.** Python cannot import a name with a hyphen, and the tests import this file.
