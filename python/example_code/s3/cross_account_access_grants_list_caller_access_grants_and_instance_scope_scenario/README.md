# Amazon S3 Access Grants cross-account scenario for the SDK for Python (boto3)

## Overview

This example shows how to use the AWS SDK for Python (boto3) to share Amazon Simple Storage
Service (Amazon S3) data across accounts with
[S3 Access Grants](https://docs.aws.amazon.com/AmazonS3/latest/userguide/access-grants.html),
using the `InstanceScope` parameter on `ListCallerAccessGrants` and `GetDataAccess`.

The scenario:

1. Deploys a CloudFormation stack (`setup.yaml`) with a private bucket, a data access role,
   and a grantee role.
2. Creates an S3 Access Grants instance and registers the bucket as a location.
3. Attaches a resource policy that lets Account B call the instance.
4. Creates a grant for the grantee role.
5. Assumes the grantee role, which acts as Account B, and lists its grants with
   `InstanceScope="ALL"`.
6. Gets temporary credentials with `GetDataAccess` and `InstanceScope="ALL"`.
7. Reads the shared object with the vended credentials.
8. Deletes everything it created, then offers to delete the stack.

The stack creates both roles in the account you run the scenario in, so one account plays
both Account A and Account B. To use a real second account, create an equivalent grantee
role there that your caller can assume.

## Prerequisites

- Python 3.
- AWS credentials with permission to create CloudFormation stacks, IAM roles, S3 buckets,
  and S3 Access Grants resources. See
  [Configuring credentials](https://boto3.amazonaws.com/v1/documentation/api/latest/guide/credentials.html).
- An AWS Region set with `AWS_DEFAULT_REGION` or your AWS config file.
- No existing S3 Access Grants instance in that Region. An account can have one instance per
  Region, and the scenario deletes the instance it creates.
- boto3 1.44.23 or later, which adds `InstanceScope`:

```
python -m pip install -r requirements.txt
```

## Run the scenario

```
python cross_account_access_grants_scenario.py
```

The scenario takes no input except a final prompt to delete the stack.

## Cost

S3 Access Grants has no charge for the instance, locations, or grants. The bucket holds one
tiny object that the scenario deletes. If you answer `n` at the final prompt, the stack
stays in your account. Delete it to remove the bucket and roles:

```
aws cloudformation delete-stack --stack-name s3-access-grants-scenario
```

## Run the tests

Unit tests use mocks and need no credentials:

```
python -m pytest test -m "not integ"
```

The integration test calls real AWS services. If the fixture stack
`s3-access-grants-scenario-fixture` does not exist, the test deploys it and deletes it
when it finishes. A stack that already exists is reused and left in place. To skip the
deployment time on repeated runs, create the stack once:

```
aws cloudformation create-stack --stack-name s3-access-grants-scenario-fixture \
    --template-body file://setup.yaml --capabilities CAPABILITY_IAM
aws cloudformation wait stack-create-complete --stack-name s3-access-grants-scenario-fixture
```

Run the test:

```
python -m pytest test -m integ
```

Delete a stack that you created ahead of time when you no longer need it.

## Additional resources

- [S3 Access Grants cross-account access](https://docs.aws.amazon.com/AmazonS3/latest/userguide/access-grants-cross-accounts.html)
- [ListCallerAccessGrants API reference](https://docs.aws.amazon.com/AmazonS3/latest/API/API_control_ListCallerAccessGrants.html)
- [GetDataAccess API reference](https://docs.aws.amazon.com/AmazonS3/latest/API/API_control_GetDataAccess.html)
- [boto3 S3 Control client](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/s3control.html)

---

Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
SPDX-License-Identifier: Apache-2.0
