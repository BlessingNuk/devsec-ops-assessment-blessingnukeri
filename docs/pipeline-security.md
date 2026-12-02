# Pipeline security (Block 2)

The workflow is `.github/workflows/secure-pipeline.yml`. It runs the security scanner from Block 1 on both apps and fails the build when the scanner fails.

## When it runs

- On every pull request to `main`. This is the quality gate: the pipeline must pass before the change is merged.
- On every push to `main`, to check what was merged.
- On demand, from the Actions tab. This works only once the workflow file exists on `main`.

## What it does

```
              +-------------+
 push / PR -> | Unit Tests  |   tests the scanner itself
              +-------------+
              +-------------------------------+
              | Scan frontend  | Scan backend |   one job per app, run in parallel
              | semgrep, trivy, gitleaks      |
              +-------------------------------+
                      |
              upload reports/<app>.json
              +-------------------------------+
              | Scan frontend image           |   builds the Dockerfile, scans it with trivy
              +-------------------------------+
                      |
              upload reports/image-frontend.json
              +-------------------------------+
              | Scan Terraform                |   trivy config + our own policy
              +-------------------------------+
                      |
              upload reports/iac-terraform.json
```

| Job | What it checks |
|---|---|
| Unit Tests | Runs the 3 scanner tests in `scripts/security-scanner/tests`. |
| Scan `country-flags-app-main` | Runs the scanner on the React frontend. |
| Scan `country-service-main` | Runs the scanner on the Spring Boot backend. |
| Scan frontend image | Builds the frontend image and scans it for HIGH and CRITICAL vulnerabilities. See `docs/container-security.md`. |
| Scan Terraform | Scans `infrastructure/terraform` for misconfigurations and checks our own naming policy. Fails on MEDIUM or higher. See `docs/iac-security.md`. |

## Scanners

| Scanner | Finds |
|---|---|
| semgrep | Insecure code patterns (SAST) |
| trivy | Known vulnerabilities in dependencies |
| gitleaks | Hardcoded secrets |

The pipeline calls one script, `security_scan.py`, which runs all three. See `scripts/security-scanner/README.md`.

## How the quality gate works

The gate is the exit code of `security_scan.py`. GitHub fails a step when its command exits with a non-zero code, and that turns the job red.

| Situation | Scanner result | Exit code | Pipeline |
|---|---|---|---|
| All scanners finish and find nothing | PASS | `0` | Job is green |
| Any scanner finds anything | FAIL | `1` | Job is red |
| A scanner is missing, crashes or times out | FAIL | `1` | Job is red |

These results come from running the same command locally:

```
$ python3 scripts/security-scanner/security_scan.py --path <folder with no problems>
Security scan status: PASS          (exit 0)

$ python3 scripts/security-scanner/security_scan.py --path <folder with a hardcoded Stripe key>
Security scan status: FAIL          (exit 1)
```

In the pipeline the script runs with `--format json`, and the output goes to `reports/<app>.json`. The log shows only whether the step passed or failed. Open the uploaded report to see which scanner found what.

## Security controls

| Control | Detail |
|---|---|
| Fail closed | A scanner that does not finish counts as a failure. A crashed scanner cannot produce a green build. |
| Both apps are always scanned | `fail-fast: false` means a failing frontend does not cancel the backend scan. |
| Report always saved | The upload step has `if: always()`, so the report exists even when the scan fails. |
| No secrets in the report | The script removes the secret value from gitleaks findings. |
| No telemetry | Semgrep runs with `--metrics=off`. |
| Limited triggers | The workflow runs only on pull requests to `main` and on pushes to `main`. A push to any other branch does not run it. |
| Scanner timeouts | Each scanner stops after 5 minutes. |

## Limits of this pipeline

This pipeline is a working baseline. It is not production-ready. These are the main gaps:

- **No warning level.** Any finding fails the build, including a low-severity one. Both apps will fail until their vulnerable dependencies are updated.
- **Semgrep and trivy versions are not pinned.** The workflow installs the newest of each. A new release can change the result without a code change. The trivy install script is also fetched from the `main` branch. Gitleaks is pinned to v8.30.1.
- **No `permissions:` block.** The job token gets the repository default. Setting `permissions: contents: read` would limit it.
- **Actions are pinned by tag** (`@v4`), not by commit SHA.
- **The Maven rate limit may affect the backend scan.** Trivy downloads Maven metadata, and Maven Central can answer `429 Too Many Requests` to shared runner IPs. If that happens, the backend job fails with "scan did not finish".
- **Not yet run on GitHub.** The commands were tested locally. The workflow file passes `actionlint` apart from one shell-quoting warning on `$GITHUB_PATH`.

## Next steps

1. Pin the tool versions and add `permissions: contents: read`.
2. Add a severity threshold, so that low findings warn and high findings fail.
3. Require the pipeline to pass before merging to `main` (branch protection).
