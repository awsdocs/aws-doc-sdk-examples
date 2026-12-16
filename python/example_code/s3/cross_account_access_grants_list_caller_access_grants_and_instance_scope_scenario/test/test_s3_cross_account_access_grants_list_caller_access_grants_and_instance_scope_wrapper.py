# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

"""
Unit tests for s3_control_access_grants_wrapper.py using botocore.stub.Stubber.
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import json
from datetime import datetime, timezone

import boto3
import pytest
from botocore.stub import Stubber

from s3_control_access_grants_wrapper import S3AccessGrantsWrapper

# ---------------------------------------------------------------------------
# Shared test constants — all satisfy S3 Control service-model constraints.
# ---------------------------------------------------------------------------
ACCOUNT_A_ID = "123456789012"
ACCOUNT_B_ID = "210987654321"
LOCATION_SCOPE = "s3://doc-example-bucket-test"
IAM_ROLE_ARN = "arn:aws:iam::123456789012:role/S3AccessGrantsRole"
GRANTEE_ARN = "arn:aws:iam::210987654321:role/CrossAccountRole"
LOCATION_ID = "abcdef01-2345-6789-abcd-ef0123456789"
GRANT_ID = "fedcba98-7654-3210-fedc-ba9876543210"
INSTANCE_ARN = "arn:aws:s3:us-east-1:123456789012:access-grants/default"
LOCATION_ARN = (
    "arn:aws:s3:us-east-1:123456789012:access-grants/default/location/"
    + LOCATION_ID
)
GRANT_ARN = (
    "arn:aws:s3:us-east-1:123456789012:access-grants/default/grant/" + GRANT_ID
)
TIMESTAMP = datetime(2025, 1, 15, 12, 0, 0, tzinfo=timezone.utc)

RESOURCE_POLICY = json.dumps(
    {
        "Version": "2012-10-17",
        "Statement": [
            {
                "Sid": "AllowCrossAccount",
                "Effect": "Allow",
                "Principal": {"AWS": ACCOUNT_B_ID},
                "Action": ["s3:ListCallerAccessGrants", "s3:GetDataAccess"],
                "Resource": INSTANCE_ARN,
            }
        ],
    }
)


@pytest.fixture
def s3_control_stubber():
    """Create a stubbed S3 Control client and wrapper."""
    client = boto3.client("s3control", region_name="us-east-1")
    wrapper = S3AccessGrantsWrapper(client)
    stubber = Stubber(client)
    return wrapper, stubber


# ===========================================================================
# CreateAccessGrantsInstance
# ===========================================================================
class TestCreateAccessGrantsInstance:
    def test_success(self, s3_control_stubber):
        wrapper, stubber = s3_control_stubber
        stubber.add_response(
            "create_access_grants_instance",
            {
                "CreatedAt": TIMESTAMP,
                "AccessGrantsInstanceId": "default",
                "AccessGrantsInstanceArn": INSTANCE_ARN,
            },
            {"AccountId": ACCOUNT_A_ID},
        )
        with stubber:
            result = wrapper.create_access_grants_instance(ACCOUNT_A_ID)
            assert result["AccessGrantsInstanceArn"] == INSTANCE_ARN
            assert result["AccessGrantsInstanceId"] == "default"

    def test_error_already_exists(self, s3_control_stubber):
        wrapper, stubber = s3_control_stubber
        stubber.add_client_error(
            "create_access_grants_instance",
            service_error_code="AccessGrantsInstanceAlreadyExists",
            service_message="Instance already exists.",
            expected_params={"AccountId": ACCOUNT_A_ID},
            http_status_code=409,
        )
        with stubber:
            with pytest.raises(Exception) as exc_info:
                wrapper.create_access_grants_instance(ACCOUNT_A_ID)
            assert (
                exc_info.value.response["Error"]["Code"]
                == "AccessGrantsInstanceAlreadyExists"
            )


# ===========================================================================
# CreateAccessGrantsLocation
# ===========================================================================
class TestCreateAccessGrantsLocation:
    def test_success(self, s3_control_stubber):
        wrapper, stubber = s3_control_stubber
        stubber.add_response(
            "create_access_grants_location",
            {
                "CreatedAt": TIMESTAMP,
                "AccessGrantsLocationId": LOCATION_ID,
                "AccessGrantsLocationArn": LOCATION_ARN,
                "LocationScope": LOCATION_SCOPE,
                "IAMRoleArn": IAM_ROLE_ARN,
            },
            {
                "AccountId": ACCOUNT_A_ID,
                "LocationScope": LOCATION_SCOPE,
                "IAMRoleArn": IAM_ROLE_ARN,
            },
        )
        with stubber:
            result = wrapper.create_access_grants_location(
                ACCOUNT_A_ID, LOCATION_SCOPE, IAM_ROLE_ARN
            )
            assert result["AccessGrantsLocationId"] == LOCATION_ID
            assert result["LocationScope"] == LOCATION_SCOPE

    def test_error_already_exists(self, s3_control_stubber):
        wrapper, stubber = s3_control_stubber
        stubber.add_client_error(
            "create_access_grants_location",
            service_error_code="AccessGrantsLocationAlreadyExistsError",
            service_message="Location already exists.",
            expected_params={
                "AccountId": ACCOUNT_A_ID,
                "LocationScope": LOCATION_SCOPE,
                "IAMRoleArn": IAM_ROLE_ARN,
            },
            http_status_code=409,
        )
        with stubber:
            with pytest.raises(Exception) as exc_info:
                wrapper.create_access_grants_location(
                    ACCOUNT_A_ID, LOCATION_SCOPE, IAM_ROLE_ARN
                )
            assert (
                exc_info.value.response["Error"]["Code"]
                == "AccessGrantsLocationAlreadyExistsError"
            )


# ===========================================================================
# PutAccessGrantsInstanceResourcePolicy
# ===========================================================================
class TestPutAccessGrantsInstanceResourcePolicy:
    def test_success(self, s3_control_stubber):
        wrapper, stubber = s3_control_stubber
        stubber.add_response(
            "put_access_grants_instance_resource_policy",
            {
                "Policy": RESOURCE_POLICY,
                "CreatedAt": TIMESTAMP,
            },
            {
                "AccountId": ACCOUNT_A_ID,
                "Policy": RESOURCE_POLICY,
            },
        )
        with stubber:
            result = wrapper.put_access_grants_instance_resource_policy(
                ACCOUNT_A_ID, RESOURCE_POLICY
            )
            assert result["Policy"] == RESOURCE_POLICY

    def test_error_invalid_policy(self, s3_control_stubber):
        wrapper, stubber = s3_control_stubber
        stubber.add_client_error(
            "put_access_grants_instance_resource_policy",
            service_error_code="InvalidResourcePolicy",
            service_message="The resource policy is malformed.",
            expected_params={
                "AccountId": ACCOUNT_A_ID,
                "Policy": RESOURCE_POLICY,
            },
            http_status_code=400,
        )
        with stubber:
            with pytest.raises(Exception) as exc_info:
                wrapper.put_access_grants_instance_resource_policy(
                    ACCOUNT_A_ID, RESOURCE_POLICY
                )
            assert (
                exc_info.value.response["Error"]["Code"]
                == "InvalidResourcePolicy"
            )


# ===========================================================================
# CreateAccessGrant
# ===========================================================================
class TestCreateAccessGrant:
    def test_success(self, s3_control_stubber):
        wrapper, stubber = s3_control_stubber
        stubber.add_response(
            "create_access_grant",
            {
                "CreatedAt": TIMESTAMP,
                "AccessGrantId": GRANT_ID,
                "AccessGrantArn": GRANT_ARN,
                "Grantee": {
                    "GranteeType": "IAM",
                    "GranteeIdentifier": GRANTEE_ARN,
                },
                "GrantScope": LOCATION_SCOPE + "/*",
                "Permission": "READ",
            },
            {
                "AccountId": ACCOUNT_A_ID,
                "AccessGrantsLocationId": LOCATION_ID,
                "Grantee": {
                    "GranteeType": "IAM",
                    "GranteeIdentifier": GRANTEE_ARN,
                },
                "Permission": "READ",
            },
        )
        with stubber:
            result = wrapper.create_access_grant(
                account_id=ACCOUNT_A_ID,
                access_grants_location_id=LOCATION_ID,
                grantee_arn=GRANTEE_ARN,
                permission="READ",
            )
            assert result["AccessGrantId"] == GRANT_ID
            assert result["Permission"] == "READ"

    def test_success_with_sub_prefix(self, s3_control_stubber):
        wrapper, stubber = s3_control_stubber
        stubber.add_response(
            "create_access_grant",
            {
                "CreatedAt": TIMESTAMP,
                "AccessGrantId": GRANT_ID,
                "AccessGrantArn": GRANT_ARN,
                "Grantee": {
                    "GranteeType": "IAM",
                    "GranteeIdentifier": GRANTEE_ARN,
                },
                "GrantScope": LOCATION_SCOPE + "/projects/teamB/*",
                "Permission": "READWRITE",
            },
            {
                "AccountId": ACCOUNT_A_ID,
                "AccessGrantsLocationId": LOCATION_ID,
                "Grantee": {
                    "GranteeType": "IAM",
                    "GranteeIdentifier": GRANTEE_ARN,
                },
                "Permission": "READWRITE",
                "AccessGrantsLocationConfiguration": {
                    "S3SubPrefix": "projects/teamB/"
                },
            },
        )
        with stubber:
            result = wrapper.create_access_grant(
                account_id=ACCOUNT_A_ID,
                access_grants_location_id=LOCATION_ID,
                grantee_arn=GRANTEE_ARN,
                permission="READWRITE",
                s3_sub_prefix="projects/teamB/",
            )
            assert result["AccessGrantId"] == GRANT_ID

    def test_error_already_exists(self, s3_control_stubber):
        wrapper, stubber = s3_control_stubber
        stubber.add_client_error(
            "create_access_grant",
            service_error_code="AccessGrantAlreadyExists",
            service_message="Grant already exists.",
            expected_params={
                "AccountId": ACCOUNT_A_ID,
                "AccessGrantsLocationId": LOCATION_ID,
                "Grantee": {
                    "GranteeType": "IAM",
                    "GranteeIdentifier": GRANTEE_ARN,
                },
                "Permission": "READ",
            },
            http_status_code=409,
        )
        with stubber:
            with pytest.raises(Exception) as exc_info:
                wrapper.create_access_grant(
                    account_id=ACCOUNT_A_ID,
                    access_grants_location_id=LOCATION_ID,
                    grantee_arn=GRANTEE_ARN,
                    permission="READ",
                )
            assert (
                exc_info.value.response["Error"]["Code"]
                == "AccessGrantAlreadyExists"
            )


# ===========================================================================
# ListCallerAccessGrants
# ===========================================================================
class TestListCallerAccessGrants:
    def test_success(self, s3_control_stubber):
        wrapper, stubber = s3_control_stubber
        stubber.add_response(
            "list_caller_access_grants",
            {
                "CallerAccessGrantsList": [
                    {
                        "Permission": "READ",
                        "GrantScope": "s3://doc-example-bucket-test/*",
                    }
                ],
            },
            {"AccountId": ACCOUNT_A_ID, "InstanceScope": "ALL"},
        )
        with stubber:
            result = wrapper.list_caller_access_grants(
                account_id=ACCOUNT_A_ID, instance_scope="ALL"
            )
            assert len(result) == 1
            assert result[0]["Permission"] == "READ"

    def test_success_paginated(self, s3_control_stubber):
        wrapper, stubber = s3_control_stubber
        stubber.add_response(
            "list_caller_access_grants",
            {
                "CallerAccessGrantsList": [
                    {
                        "Permission": "READ",
                        "GrantScope": "s3://doc-example-bucket-test/a/*",
                    }
                ],
                "NextToken": "token1",
            },
            {"AccountId": ACCOUNT_A_ID, "InstanceScope": "ALL"},
        )
        stubber.add_response(
            "list_caller_access_grants",
            {
                "CallerAccessGrantsList": [
                    {
                        "Permission": "WRITE",
                        "GrantScope": "s3://doc-example-bucket-test/b/*",
                    }
                ],
            },
            {
                "AccountId": ACCOUNT_A_ID,
                "InstanceScope": "ALL",
                "NextToken": "token1",
            },
        )
        with stubber:
            result = wrapper.list_caller_access_grants(
                account_id=ACCOUNT_A_ID, instance_scope="ALL"
            )
            assert len(result) == 2

    def test_error_instance_not_exists(self, s3_control_stubber):
        wrapper, stubber = s3_control_stubber
        stubber.add_client_error(
            "list_caller_access_grants",
            service_error_code="AccessGrantsInstanceNotExistsError",
            service_message="Instance does not exist.",
            expected_params={
                "AccountId": ACCOUNT_A_ID,
                "InstanceScope": "ALL",
            },
            http_status_code=404,
        )
        with stubber:
            with pytest.raises(Exception) as exc_info:
                wrapper.list_caller_access_grants(
                    account_id=ACCOUNT_A_ID, instance_scope="ALL"
                )
            assert (
                exc_info.value.response["Error"]["Code"]
                == "AccessGrantsInstanceNotExistsError"
            )


# ===========================================================================
# GetDataAccess
# ===========================================================================
class TestGetDataAccess:
    def test_success(self, s3_control_stubber):
        wrapper, stubber = s3_control_stubber
        stubber.add_response(
            "get_data_access",
            {
                "Credentials": {
                    "AccessKeyId": "AKIAIOSFODNN7EXAMPLE",
                    "SecretAccessKey": "wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY",
                    "SessionToken": "FwoGZXIvYXdzEBAaDHqa0AP1R",
                    "Expiration": TIMESTAMP,
                },
                "MatchedGrantTarget": LOCATION_SCOPE + "/*",
            },
            {
                "AccountId": ACCOUNT_A_ID,
                "Target": LOCATION_SCOPE,
                "Permission": "READ",
                "InstanceScope": "ALL",
            },
        )
        with stubber:
            result = wrapper.get_data_access(
                account_id=ACCOUNT_A_ID,
                target=LOCATION_SCOPE,
                permission="READ",
                instance_scope="ALL",
            )
            assert "Credentials" in result
            assert result["Credentials"]["AccessKeyId"] == "AKIAIOSFODNN7EXAMPLE"
            assert result["MatchedGrantTarget"] == LOCATION_SCOPE + "/*"

    def test_error_instance_not_exists(self, s3_control_stubber):
        wrapper, stubber = s3_control_stubber
        stubber.add_client_error(
            "get_data_access",
            service_error_code="AccessGrantsInstanceNotExistsError",
            service_message="Instance does not exist.",
            expected_params={
                "AccountId": ACCOUNT_A_ID,
                "Target": LOCATION_SCOPE,
                "Permission": "READ",
                "InstanceScope": "ALL",
            },
            http_status_code=404,
        )
        with stubber:
            with pytest.raises(Exception) as exc_info:
                wrapper.get_data_access(
                    account_id=ACCOUNT_A_ID,
                    target=LOCATION_SCOPE,
                    permission="READ",
                    instance_scope="ALL",
                )
            assert (
                exc_info.value.response["Error"]["Code"]
                == "AccessGrantsInstanceNotExistsError"
            )


# ===========================================================================
# DeleteAccessGrant
# ===========================================================================
class TestDeleteAccessGrant:
    def test_success(self, s3_control_stubber):
        wrapper, stubber = s3_control_stubber
        stubber.add_response(
            "delete_access_grant",
            {},
            {"AccountId": ACCOUNT_A_ID, "AccessGrantId": GRANT_ID},
        )
        with stubber:
            wrapper.delete_access_grant(ACCOUNT_A_ID, GRANT_ID)

    def test_error_instance_not_exists(self, s3_control_stubber):
        wrapper, stubber = s3_control_stubber
        stubber.add_client_error(
            "delete_access_grant",
            service_error_code="AccessGrantsInstanceNotExistsError",
            service_message="Instance does not exist.",
            expected_params={
                "AccountId": ACCOUNT_A_ID,
                "AccessGrantId": GRANT_ID,
            },
            http_status_code=404,
        )
        with stubber:
            with pytest.raises(Exception) as exc_info:
                wrapper.delete_access_grant(ACCOUNT_A_ID, GRANT_ID)
            assert (
                exc_info.value.response["Error"]["Code"]
                == "AccessGrantsInstanceNotExistsError"
            )


# ===========================================================================
# DeleteAccessGrantsLocation
# ===========================================================================
class TestDeleteAccessGrantsLocation:
    def test_success(self, s3_control_stubber):
        wrapper, stubber = s3_control_stubber
        stubber.add_response(
            "delete_access_grants_location",
            {},
            {
                "AccountId": ACCOUNT_A_ID,
                "AccessGrantsLocationId": LOCATION_ID,
            },
        )
        with stubber:
            wrapper.delete_access_grants_location(ACCOUNT_A_ID, LOCATION_ID)

    def test_error_location_not_empty(self, s3_control_stubber):
        wrapper, stubber = s3_control_stubber
        stubber.add_client_error(
            "delete_access_grants_location",
            service_error_code="AccessGrantsLocationNotEmptyError",
            service_message="Location still has associated grants.",
            expected_params={
                "AccountId": ACCOUNT_A_ID,
                "AccessGrantsLocationId": LOCATION_ID,
            },
            http_status_code=400,
        )
        with stubber:
            with pytest.raises(Exception) as exc_info:
                wrapper.delete_access_grants_location(
                    ACCOUNT_A_ID, LOCATION_ID
                )
            assert (
                exc_info.value.response["Error"]["Code"]
                == "AccessGrantsLocationNotEmptyError"
            )


# ===========================================================================
# DeleteAccessGrantsInstance
# ===========================================================================
class TestDeleteAccessGrantsInstance:
    def test_success(self, s3_control_stubber):
        wrapper, stubber = s3_control_stubber
        stubber.add_response(
            "delete_access_grants_instance",
            {},
            {"AccountId": ACCOUNT_A_ID},
        )
        with stubber:
            wrapper.delete_access_grants_instance(ACCOUNT_A_ID)

    def test_error_instance_not_empty(self, s3_control_stubber):
        wrapper, stubber = s3_control_stubber
        stubber.add_client_error(
            "delete_access_grants_instance",
            service_error_code="AccessGrantsInstanceNotEmptyError",
            service_message="Instance still has registered locations.",
            expected_params={"AccountId": ACCOUNT_A_ID},
            http_status_code=400,
        )
        with stubber:
            with pytest.raises(Exception) as exc_info:
                wrapper.delete_access_grants_instance(ACCOUNT_A_ID)
            assert (
                exc_info.value.response["Error"]["Code"]
                == "AccessGrantsInstanceNotEmptyError"
            )
