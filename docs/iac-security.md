# Infrastructure as code security (Block 4)

This block uses Terraform to create one S3 bucket, scans it for misconfigurations, and checks it against one policy of our own.

| Deliverable | File |
|---|---|
| Terraform | `infrastructure/terraform/main.tf` |
| Custom policy | `infrastructure/policies/bucket_name.rego` |
| Scan | `Scan Terraform` job in `.github/workflows/secure-pipeline.yml` |
| Saved report | `reports/block4-iac-scan.json` (local run), `scan-iac-terraform` artifact (pipeline) |

## What the Terraform creates

One S3 bucket, with these protections:

| Resource | What it does |
|---|---|
| `aws_s3_bucket_public_access_block` | Nobody can make the bucket or its objects public. |
| `aws_s3_bucket_ownership_controls` | Switches ACLs off, so access depends only on IAM and bucket policies. |
| `aws_s3_bucket_server_side_encryption_configuration` | Encrypts objects at rest with AES-256. |
| `aws_s3_bucket_versioning` | Keeps old versions, so a deleted or overwritten object can be recovered. |
| `aws_s3_bucket_policy` | Refuses any request that does not use HTTPS. |

The AWS provider is pinned to `~> 6.0`. `terraform fmt` and `terraform validate` both pass. I did not run `terraform apply`, so the bucket has not been created.

## Security scanning

The scanner is `trivy config`. Trivy already scans the dependencies and the container image in this project, so it needs no extra tool.

```
trivy config --config-check infrastructure/policies --check-namespaces user infrastructure/terraform
```

### Result

59 checks passed and 2 failed. This block does not fix them, so that the report shows what the scanner finds.

| ID | Severity | Finding |
|---|---|---|
| AWS-0132 | HIGH | The bucket is encrypted with an AWS-managed key, not a customer-managed KMS key. A KMS key gives you key rotation, access control and an audit trail. |
| AWS-0089 | LOW | The bucket has no access logging. |

## Policy validation

A policy is a rule of our own that the scanner enforces, on top of its built-in checks. This one is written in Rego, the policy language Trivy uses.

**Rule `USER-S3-0001` (MEDIUM): an S3 bucket name must start with `devsecops-`.**

| Config | Result |
|---|---|
| Bucket `devsecops-assessment-bucket-3439` (the real config) | Passes. The passed checks go from 59 to 60. |
| Bucket `devsecops-example` | Passes. |
| Bucket `my-random-bucket` | **Fails:** `Bucket name 'my-random-bucket' does not start with 'devsecops-'.` |

## Quality gate in the pipeline

The `Scan Terraform` job runs the scan twice. The first run saves the full JSON report. The second run fails the job with exit code 1 when it finds anything at **MEDIUM or higher**. That includes our MEDIUM policy, so a badly named bucket blocks the build. The LOW logging finding is reported but does not block.

Because `AWS-0132` is HIGH, the job is red today. This is intended: the finding is shown, not hidden.

## Secret management

This Terraform needs no secrets, and the approach keeps it that way:

| Control | Detail |
|---|---|
| No credentials in the code | The AWS provider block has no keys. Terraform reads credentials from the environment. |
| Short-lived credentials | Locally, use AWS SSO. In CI, use GitHub OIDC to assume an IAM role, so the pipeline needs no stored access key. |
| Secret files stay out of git | `.gitignore` excludes `*.tfstate`, `*.tfstate.*`, `*.tfvars` and `.terraform/`. State files can contain secret values. |
| Secrets scanning | The pipeline's gitleaks scan runs over the whole repository, including these files. |
| Real secrets would come from a vault | If a resource needed a password, read it from AWS Secrets Manager with a data source, or pass it as a `sensitive = true` variable. Never write it in `main.tf`. |

## Limits

- **Not applied.** Nothing was created in AWS. The scan reads the code only.
- **Local state.** There is no remote backend. For a team, store the state in an encrypted S3 bucket with locking.
- **Two open findings** (above), left in on purpose.
- **Only one policy.** It is an example of how to add a rule, not a full policy set.
- **The provider lock file is git-ignored.** The usual advice is to commit `.terraform.lock.hcl`, because it pins the exact provider version.
- **Trivy's checks are fetched at run time.** A new Trivy release can add or change checks, so the result can change without a code change.
- **Not yet run on GitHub.** The commands were run locally, in a copy of the repo with no `.terraform` folder.
