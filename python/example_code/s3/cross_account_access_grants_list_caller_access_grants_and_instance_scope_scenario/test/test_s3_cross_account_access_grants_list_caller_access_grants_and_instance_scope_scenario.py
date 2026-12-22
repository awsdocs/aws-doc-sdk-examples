# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

"""
Unit tests for the CrossAccountAccessGrantsScenario class. The wrapper and the
AWS clients are mocked, so the tests check the order of the calls and the cleanup.
"""

from unittest.mock import MagicMock, patch

import pytest
from botocore.exceptions import ClientError

from cross_account_access_grants_scenario import (
    SHARED_OBJECT_KEY,
    CrossAccountAccessGrantsScenario,
)

ACCOUNT_ID = "123456789012"
BUCKET = "amzn-s3-demo-bucket"
DATA_ROLE_ARN = "arn:aws:iam::123456789012:role/DataAccessRole"
GRANTEE_ARN = "arn:aws:iam::210987654321:role/GranteeRole"
INSTANCE_ARN = "arn:aws:s3:us-east-1:123456789012:access-grants/default"


def make_wrapper():
    wrapper = MagicMock()
    wrapper.create_access_grants_instance.return_value = {
        "AccessGrantsInstanceArn": INSTANCE_ARN
    }
    wrapper.create_access_grants_location.return_value = {
        "AccessGrantsLocationId": "loc-1"
    }
    wrapper.put_access_grants_instance_resource_policy.return_value = {"Policy": "{}"}
    wrapper.create_access_grant.return_value = {
        "AccessGrantId": "grant-1",
        "GrantScope": f"s3://{BUCKET}/shared-data/*",
    }
    return wrapper


def make_grantee_wrapper():
    grantee = MagicMock()
    grantee.list_caller_access_grants.return_value = [
        {"GrantScope": "s3://b/shared-data/*", "Permission": "READ"}
    ]
    grantee.get_data_access.return_value = {
        "Credentials": {
            "AccessKeyId": "AKIAIOSFODNN7EXAMPLE",
            "SecretAccessKey": "secret",
            "SessionToken": "token",
            "Expiration": "2026-01-01T00:00:00Z",
        },
        "MatchedGrantTarget": "s3://b/shared-data/*",
    }
    return grantee


def make_scenario(wrapper):
    return CrossAccountAccessGrantsScenario(wrapper, MagicMock(), MagicMock(), None)


def run(scenario):
    grantee = make_grantee_wrapper()
    vended_s3 = MagicMock()
    vended_s3.get_object.return_value = {"Body": MagicMock(read=lambda: b"hello")}
    with patch.object(scenario, "_create_grantee_wrapper", return_value=grantee):
        with patch("cross_account_access_grants_scenario.boto3.client") as client:
            client.return_value = vended_s3
            scenario.run_scenario(ACCOUNT_ID, BUCKET, DATA_ROLE_ARN, GRANTEE_ARN)
    return grantee


def test_run_scenario_calls_in_order_and_cleans_up():
    wrapper = make_wrapper()
    scenario = make_scenario(wrapper)

    grantee = run(scenario)

    names = [call[0] for call in wrapper.method_calls]
    assert names == [
        "create_access_grants_instance",
        "create_access_grants_location",
        "put_access_grants_instance_resource_policy",
        "create_access_grant",
        "delete_access_grant",
        "delete_access_grants_location",
        "delete_access_grants_instance",
    ]
    grantee.list_caller_access_grants.assert_called_once_with(
        account_id=ACCOUNT_ID, instance_scope="ALL"
    )
    assert grantee.get_data_access.call_args.kwargs["instance_scope"] == "ALL"
    scenario.s3_client.delete_object.assert_called_once_with(
        Bucket=BUCKET, Key=SHARED_OBJECT_KEY
    )


def test_resource_policy_names_account_b():
    wrapper = make_wrapper()
    run(make_scenario(wrapper))

    policy = wrapper.put_access_grants_instance_resource_policy.call_args.kwargs[
        "policy"
    ]
    assert '"AWS": "210987654321"' in policy
    assert INSTANCE_ARN in policy


def test_cleanup_runs_when_a_step_fails():
    wrapper = make_wrapper()
    wrapper.create_access_grant.side_effect = ClientError(
        {"Error": {"Code": "AccessDenied", "Message": "no"}}, "CreateAccessGrant"
    )
    scenario = make_scenario(wrapper)

    with pytest.raises(ClientError):
        scenario.run_scenario(ACCOUNT_ID, BUCKET, DATA_ROLE_ARN, GRANTEE_ARN)

    wrapper.delete_access_grant.assert_not_called()
    wrapper.delete_access_grants_location.assert_called_once_with(ACCOUNT_ID, "loc-1")
    wrapper.delete_access_grants_instance.assert_called_once_with(ACCOUNT_ID)
    scenario.s3_client.delete_object.assert_called_once_with(
        Bucket=BUCKET, Key=SHARED_OBJECT_KEY
    )


def test_cleanup_continues_after_a_delete_fails():
    wrapper = make_wrapper()
    wrapper.delete_access_grant.side_effect = ClientError(
        {"Error": {"Code": "InternalError", "Message": "x"}}, "DeleteAccessGrant"
    )
    scenario = make_scenario(wrapper)

    run(scenario)

    wrapper.delete_access_grants_location.assert_called_once()
    wrapper.delete_access_grants_instance.assert_called_once()


def test_existing_instance_is_not_deleted():
    wrapper = make_wrapper()
    wrapper.create_access_grants_instance.side_effect = ClientError(
        {"Error": {"Code": "AccessGrantsInstanceAlreadyExists", "Message": "x"}},
        "CreateAccessGrantsInstance",
    )
    scenario = make_scenario(wrapper)

    with pytest.raises(ClientError):
        scenario.run_scenario(ACCOUNT_ID, BUCKET, DATA_ROLE_ARN, GRANTEE_ARN)

    wrapper.delete_access_grants_instance.assert_not_called()


def test_deploy_stack_reuses_existing_stack():
    cfn = MagicMock()
    cfn.create_stack.side_effect = ClientError(
        {"Error": {"Code": "AlreadyExistsException", "Message": "x"}}, "CreateStack"
    )
    cfn.describe_stacks.return_value = {
        "Stacks": [{"Outputs": [{"OutputKey": "BucketName", "OutputValue": "b"}]}]
    }
    scenario = CrossAccountAccessGrantsScenario(MagicMock(), MagicMock(), None, cfn)

    outputs = scenario.deploy_stack("my-stack")

    assert outputs == {"BucketName": "b"}
    assert scenario.stack_deployed is False
    scenario.delete_stack()
    cfn.delete_stack.assert_not_called()


def test_deploy_and_delete_new_stack():
    cfn = MagicMock()
    cfn.describe_stacks.return_value = {"Stacks": [{"Outputs": []}]}
    scenario = CrossAccountAccessGrantsScenario(MagicMock(), MagicMock(), None, cfn)

    scenario.deploy_stack("my-stack")
    assert scenario.stack_deployed is True
    cfn.get_waiter.assert_called_with("stack_create_complete")
    cfn.get_waiter.return_value.wait.assert_called_once_with(StackName="my-stack")

    scenario.delete_stack()
    cfn.delete_stack.assert_called_once_with(StackName="my-stack")
    cfn.get_waiter.assert_called_with("stack_delete_complete")
    assert cfn.get_waiter.return_value.wait.call_count == 2
