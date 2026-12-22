# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

"""
Integration test for the cross-account access grants scenario.

The test runs against real AWS services, so it is marked with
@pytest.mark.integ and runs with `pytest -m integ`. It uses the CloudFormation
fixture stack that is described by setup.yaml. If the stack does not exist, the
test deploys it and deletes it again when the test finishes. A stack that already
exists, for example one you created ahead of time to speed up runs, is reused and
left in place:

    aws cloudformation create-stack \
        --stack-name s3-access-grants-scenario-fixture \
        --template-body file://setup.yaml \
        --capabilities CAPABILITY_IAM

The AWS account must not already have an S3 Access Grants instance in the test
Region, because the scenario creates one and deletes it again.
"""

import boto3
import pytest
from botocore.exceptions import ClientError

from cross_account_access_grants_scenario import CrossAccountAccessGrantsScenario
from s3_control_access_grants_wrapper import S3AccessGrantsWrapper

FIXTURE_STACK_NAME = "s3-access-grants-scenario-fixture"


@pytest.fixture(name="scenario")
def fixture_scenario():
    """Creates the scenario object and tears down a stack that the test deployed."""
    scenario = CrossAccountAccessGrantsScenario(
        S3AccessGrantsWrapper.from_client(),
        boto3.client("s3"),
        boto3.client("sts"),
        boto3.client("cloudformation"),
    )
    yield scenario
    scenario.delete_stack()


@pytest.mark.integ
def test_cross_account_access_grants_scenario(scenario):
    """Deploys the fixture stack if needed and runs the full scenario."""
    stack_outputs = scenario.deploy_stack(FIXTURE_STACK_NAME)
    account_id = scenario.sts_client.get_caller_identity()["Account"]

    # run_scenario deletes everything it creates in its own finally block.
    scenario.run_scenario(
        account_a_id=account_id,
        bucket_name=stack_outputs["BucketName"],
        data_access_role_arn=stack_outputs["DataAccessRoleArn"],
        grantee_role_arn=stack_outputs["GranteeRoleArn"],
    )

    with pytest.raises(ClientError) as exc_info:
        scenario.wrapper.s3_control_client.get_access_grants_instance(
            AccountId=account_id
        )
    assert exc_info.value.response["Error"]["Code"] == (
        "AccessGrantsInstanceNotExistsError"
    )
