# DevSecOps Assessment

he two applications in `application/` come from [kamo62/assess](https://github.com/kamo62/assess). Everything else in this repository was added for the assessment.

## Blocks completed

| Block | What I built | Where to find it |
|---|---|---|
| **1. Security Automation** (required): Multi-Scanner Orchestrator | A Python script that runs semgrep, gitleaks and trivy on a folder and returns one pass or fail result. | Code: [`scripts/security-scanner/`](scripts/security-scanner). Docs: [`docs/multi-scanner.md`](docs/multi-scanner.md) |
| **2. Pipeline Security** | A GitHub Actions workflow with unit tests, scans and quality gates. | Workflow: [`.github/workflows/secure-pipeline.yml`](.github/workflows/secure-pipeline.yml). Docs: [`docs/pipeline-security.md`](docs/pipeline-security.md) |
| **3. Container Security** | A multi-stage, non-root Dockerfile for the frontend, a hardened Compose file and an image scan. | Dockerfile: [`application/country-flags-app-main/Dockerfile`](application/country-flags-app-main/Dockerfile). Compose: [`infrastructure/docker-compose.yml`](infrastructure/docker-compose.yml). Docs: [`docs/container-security.md`](docs/container-security.md) |
| **4. Infrastructure as Code Security** | Terraform for one S3 bucket, a scan with `trivy config`, and a custom policy. | Terraform: [`infrastructure/terraform/`](infrastructure/terraform). Policy: [`infrastructure/policies/`](infrastructure/policies). Docs: [`docs/iac-security.md`](docs/iac-security.md) |

I did not do the Incident Response or Architecture Design blocks.

## File structure

```
.
├── .github/workflows/
│   └── secure-pipeline.yml       Block 2 (also runs the scans for Blocks 1, 3 and 4)
├── application/
│   ├── country-flags-app-main/   React frontend, plus Dockerfile, nginx.conf (Block 3)
│   └── country-service-main/     Spring Boot backend, as provided
├── docs/
│   ├── multi-scanner.md          Block 1
│   ├── pipeline-security.md      Block 2
│   ├── container-security.md     Block 3
│   └── iac-security.md           Block 4
├── infrastructure/
│   ├── docker-compose.yml        Block 3: hardened frontend service
│   ├── policies/bucket_name.rego Block 4: custom naming policy
│   └── terraform/main.tf         Block 4: S3 bucket
├── reports/                      Saved scan results (JSON)
└── scripts/security-scanner/     Block 1
    ├── security_scan.py          Entry point
    ├── scanners/                 One file per scanner
    └── tests/                    Unit tests
```



## How to run things

Run these from the repository root. The scanner needs `semgrep`, `gitleaks` and `trivy` on your `PATH`.

| Task | Command |
|---|---|
| Scan an app (Block 1) | `python3 scripts/security-scanner/security_scan.py --path application/country-flags-app-main --format json` |
| Run the scanner tests (Block 1) | `cd scripts/security-scanner && python3 -m unittest discover tests` |
| Start the hardened frontend (Block 3) | `docker compose -f infrastructure/docker-compose.yml up --build`, then open `http://localhost:3000` |
| Scan the Terraform and the policy (Block 4) | `trivy config --config-check infrastructure/policies --check-namespaces user --skip-dirs .terraform infrastructure/terraform` |

## Scan reports

The `reports/` folder holds saved scan output. The pipeline also uploads a report for each job as a build artifact.

| File | What it is |
|---|---|
| `reports/block3-container-scan.json` | Trivy scan of the frontend image (28 HIGH or CRITICAL findings in the base image) |
| `reports/block4-iac-scan.json` | Trivy scan of the Terraform (2 findings: `AWS-0132` HIGH, `AWS-0089` LOW) |
| `reports/country-flags-app-main.json` | Output of the Block 1 scanner on the frontend |
| `reports/image-frontend.json` | An earlier output of the image scan |

## The pipeline is red on purpose

The quality gate fails the build when a scan reports findings, and I did not fix the findings. The goal of these blocks is to show that the scanners catch them. The `Unit Tests` job passes. The scan jobs fail their gate. Each scan job uploads its report, so you can see what it found.

## AI assistance

I used OpenCode with Claude (Anthropic) as an assistant. I chose the blocks and the approach, wrote the first version of code, and made many edits myself, often to make the code simpler. The assistant reviewed my code and found bugs, wrote most of the documentation (the docs and this README). I reviewed and edited its output.
