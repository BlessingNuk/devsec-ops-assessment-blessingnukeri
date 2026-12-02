# METADATA
# title: S3 bucket names must start with devsecops-
# description: Bucket names must follow the team naming convention.
# schemas:
# - input: schema["cloud"]
# custom:
#   id: USER-S3-0001
#   severity: MEDIUM
package user.aws.s3.bucket_name

import rego.v1

deny contains res if {
    some bucket in input.aws.s3.buckets
    not startswith(bucket.name.value, "devsecops-")

    res := result.new(
        sprintf("Bucket name '%s' does not start with 'devsecops-'.", [bucket.name.value]),
        bucket.name
    )
}ls