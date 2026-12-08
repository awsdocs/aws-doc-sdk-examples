# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

"""
Unit tests for CloudWatchLogsWrapper using botocore.stub.Stubber.
Tests every wrapper method with a success case and an error case.
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import json
import time

import boto3
import pytest
from botocore.exceptions import ClientError
from botocore.stub import Stubber

from logs_wrapper import CloudWatchLogsWrapper


# ---------------------------------------------------------------------------
# Fixture constants that satisfy CloudWatch Logs service-model constraints
# ---------------------------------------------------------------------------
LOG_GROUP_NAME = "test-log-group-name"
LOG_STREAM_NAME = "test-log-stream-name"
POLICY_NAME = "test-retention-policy"
LOG_GROUP_PREFIX = "test-"


@pytest.fixture
def wrapper_and_stubber():
    """Creates a CloudWatchLogsWrapper with a stubbed client."""
    client = boto3.client("logs", region_name="us-east-1")
    stubber = Stubber(client)
    wrapper = CloudWatchLogsWrapper(client)
    return wrapper, stubber


# ---------------------------------------------------------------------------
# CreateLogGroup
# ---------------------------------------------------------------------------
class TestCreateLogGroup:
    def test_create_log_group_success(self, wrapper_and_stubber):
        wrapper, stubber = wrapper_and_stubber
        stubber.add_response(
            "create_log_group",
            {},
            {"logGroupName": LOG_GROUP_NAME, "logGroupClass": "STANDARD"},
        )
        with stubber:
            wrapper.create_log_group(LOG_GROUP_NAME, "STANDARD")

    def test_create_log_group_already_exists(self, wrapper_and_stubber):
        wrapper, stubber = wrapper_and_stubber
        stubber.add_client_error(
            "create_log_group",
            service_error_code="ResourceAlreadyExistsException",
            service_message="Log group already exists.",
            expected_params={
                "logGroupName": LOG_GROUP_NAME,
                "logGroupClass": "STANDARD",
            },
        )
        with stubber:
            # Should not raise because the wrapper catches ResourceAlreadyExistsException
            wrapper.create_log_group(LOG_GROUP_NAME, "STANDARD")

    def test_create_log_group_error(self, wrapper_and_stubber):
        wrapper, stubber = wrapper_and_stubber
        stubber.add_client_error(
            "create_log_group",
            service_error_code="ServiceUnavailableException",
            service_message="Service unavailable.",
            expected_params={
                "logGroupName": LOG_GROUP_NAME,
                "logGroupClass": "STANDARD",
            },
        )
        with stubber:
            with pytest.raises(ClientError) as exc_info:
                wrapper.create_log_group(LOG_GROUP_NAME, "STANDARD")
            assert (
                exc_info.value.response["Error"]["Code"]
                == "ServiceUnavailableException"
            )

    def test_create_log_group_no_class(self, wrapper_and_stubber):
        wrapper, stubber = wrapper_and_stubber
        stubber.add_response(
            "create_log_group",
            {},
            {"logGroupName": LOG_GROUP_NAME},
        )
        with stubber:
            wrapper.create_log_group(LOG_GROUP_NAME)


# ---------------------------------------------------------------------------
# CreateLogStream
# ---------------------------------------------------------------------------
class TestCreateLogStream:
    def test_create_log_stream_success(self, wrapper_and_stubber):
        wrapper, stubber = wrapper_and_stubber
        stubber.add_response(
            "create_log_stream",
            {},
            {
                "logGroupName": LOG_GROUP_NAME,
                "logStreamName": LOG_STREAM_NAME,
            },
        )
        with stubber:
            wrapper.create_log_stream(LOG_GROUP_NAME, LOG_STREAM_NAME)

    def test_create_log_stream_already_exists(self, wrapper_and_stubber):
        wrapper, stubber = wrapper_and_stubber
        stubber.add_client_error(
            "create_log_stream",
            service_error_code="ResourceAlreadyExistsException",
            service_message="Log stream already exists.",
            expected_params={
                "logGroupName": LOG_GROUP_NAME,
                "logStreamName": LOG_STREAM_NAME,
            },
        )
        with stubber:
            # Should not raise because the wrapper catches ResourceAlreadyExistsException
            wrapper.create_log_stream(LOG_GROUP_NAME, LOG_STREAM_NAME)

    def test_create_log_stream_error(self, wrapper_and_stubber):
        wrapper, stubber = wrapper_and_stubber
        stubber.add_client_error(
            "create_log_stream",
            service_error_code="ServiceUnavailableException",
            service_message="Service unavailable.",
            expected_params={
                "logGroupName": LOG_GROUP_NAME,
                "logStreamName": LOG_STREAM_NAME,
            },
        )
        with stubber:
            with pytest.raises(ClientError) as exc_info:
                wrapper.create_log_stream(LOG_GROUP_NAME, LOG_STREAM_NAME)
            assert (
                exc_info.value.response["Error"]["Code"]
                == "ServiceUnavailableException"
            )


# ---------------------------------------------------------------------------
# PutLogEvents
# ---------------------------------------------------------------------------
class TestPutLogEvents:
    def test_put_log_events_success(self, wrapper_and_stubber):
        wrapper, stubber = wrapper_and_stubber
        messages = ["Log message 1", "Log message 2"]
        # We use ANY for logEvents since the timestamp is dynamic
        stubber.add_response(
            "put_log_events",
            {"nextSequenceToken": "token123"},
        )
        with stubber:
            response = wrapper.put_log_events(
                LOG_GROUP_NAME, LOG_STREAM_NAME, messages
            )
            assert "nextSequenceToken" in response

    def test_put_log_events_error(self, wrapper_and_stubber):
        wrapper, stubber = wrapper_and_stubber
        messages = ["Log message 1"]
        stubber.add_client_error(
            "put_log_events",
            service_error_code="InvalidParameterException",
            service_message="Invalid parameter.",
        )
        with stubber:
            with pytest.raises(ClientError) as exc_info:
                wrapper.put_log_events(
                    LOG_GROUP_NAME, LOG_STREAM_NAME, messages
                )
            assert (
                exc_info.value.response["Error"]["Code"]
                == "InvalidParameterException"
            )


# ---------------------------------------------------------------------------
# PutRetentionPolicy
# ---------------------------------------------------------------------------
class TestPutRetentionPolicy:
    def test_put_retention_policy_success(self, wrapper_and_stubber):
        wrapper, stubber = wrapper_and_stubber
        stubber.add_response(
            "put_retention_policy",
            {},
            {"logGroupName": LOG_GROUP_NAME, "retentionInDays": 365},
        )
        with stubber:
            wrapper.put_retention_policy(LOG_GROUP_NAME, 365)

    def test_put_retention_policy_error(self, wrapper_and_stubber):
        wrapper, stubber = wrapper_and_stubber
        stubber.add_client_error(
            "put_retention_policy",
            service_error_code="ResourceNotFoundException",
            service_message="Log group not found.",
            expected_params={
                "logGroupName": LOG_GROUP_NAME,
                "retentionInDays": 365,
            },
        )
        with stubber:
            with pytest.raises(ClientError) as exc_info:
                wrapper.put_retention_policy(LOG_GROUP_NAME, 365)
            assert (
                exc_info.value.response["Error"]["Code"]
                == "ResourceNotFoundException"
            )


# ---------------------------------------------------------------------------
# DescribeLogGroups
# ---------------------------------------------------------------------------
class TestDescribeLogGroups:
    def test_describe_log_groups_success(self, wrapper_and_stubber):
        wrapper, stubber = wrapper_and_stubber
        stubber.add_response(
            "describe_log_groups",
            {
                "logGroups": [
                    {
                        "logGroupName": LOG_GROUP_NAME,
                        "creationTime": 1700000000000,
                        "retentionInDays": 90,
                        "storedBytes": 1024,
                        "arn": f"arn:aws:logs:us-east-1:123456789012:log-group:{LOG_GROUP_NAME}:*",
                    }
                ]
            },
        )
        with stubber:
            result = wrapper.describe_log_groups(
                log_group_name_prefix=LOG_GROUP_PREFIX
            )
            assert len(result) == 1
            assert result[0]["logGroupName"] == LOG_GROUP_NAME

    def test_describe_log_groups_error(self, wrapper_and_stubber):
        wrapper, stubber = wrapper_and_stubber
        stubber.add_client_error(
            "describe_log_groups",
            service_error_code="InvalidParameterException",
            service_message="Invalid parameter.",
        )
        with stubber:
            with pytest.raises(ClientError) as exc_info:
                wrapper.describe_log_groups(log_group_name_prefix=LOG_GROUP_PREFIX)
            assert (
                exc_info.value.response["Error"]["Code"]
                == "InvalidParameterException"
            )


# ---------------------------------------------------------------------------
# PutAccountPolicy
# ---------------------------------------------------------------------------
class TestPutAccountPolicy:
    def _make_policy_document(self):
        return json.dumps(
            {"retentionInDays": 90, "enforcementMode": "RETROACTIVE"}
        )

    def test_put_account_policy_success(self, wrapper_and_stubber):
        wrapper, stubber = wrapper_and_stubber
        policy_doc = self._make_policy_document()
        stubber.add_response(
            "put_account_policy",
            {
                "accountPolicy": {
                    "policyName": POLICY_NAME,
                    "policyDocument": policy_doc,
                    "policyType": "RETENTION_POLICY",
                    "scope": "ALL",
                    "selectionCriteria": 'LogGroupNamePrefix="test-"',
                    "accountId": "123456789012",
                    "lastUpdatedTime": 1700000000000,
                }
            },
        )
        with stubber:
            response = wrapper.put_account_policy(
                policy_name=POLICY_NAME,
                policy_document=policy_doc,
                policy_type="RETENTION_POLICY",
                selection_criteria='LogGroupNamePrefix="test-"',
                dry_run=False,
            )
            assert "accountPolicy" in response

    def test_put_account_policy_dry_run(self, wrapper_and_stubber):
        wrapper, stubber = wrapper_and_stubber
        policy_doc = self._make_policy_document()
        stubber.add_response(
            "put_account_policy",
            {
                "dryRunResult": {
                    "totalMatchedLogGroups": 2,
                    "increasedRetentionLogGroupCount": 0,
                    "decreasedRetentionLogGroupCount": 1,
                    "unchangedRetentionLogGroupCount": 1,
                    "failedAnalysisCount": 0,
                    "topLogGroupsImpacted": [
                        {
                            "logGroupName": LOG_GROUP_NAME,
                            "currentRetention": "365",
                            "proposedRetention": "90",
                            "storedBytes": 1024,
                        }
                    ],
                }
            },
        )
        with stubber:
            response = wrapper.put_account_policy(
                policy_name=POLICY_NAME,
                policy_document=policy_doc,
                policy_type="RETENTION_POLICY",
                selection_criteria='LogGroupNamePrefix="test-"',
                dry_run=True,
            )
            assert "dryRunResult" in response
            assert response["dryRunResult"]["totalMatchedLogGroups"] == 2

    def test_put_account_policy_error(self, wrapper_and_stubber):
        wrapper, stubber = wrapper_and_stubber
        policy_doc = self._make_policy_document()
        stubber.add_client_error(
            "put_account_policy",
            service_error_code="InvalidParameterException",
            service_message="Invalid parameter.",
        )
        with stubber:
            with pytest.raises(ClientError) as exc_info:
                wrapper.put_account_policy(
                    policy_name=POLICY_NAME,
                    policy_document=policy_doc,
                    policy_type="RETENTION_POLICY",
                    dry_run=False,
                )
            assert (
                exc_info.value.response["Error"]["Code"]
                == "InvalidParameterException"
            )


# ---------------------------------------------------------------------------
# DescribeAccountPolicies
# ---------------------------------------------------------------------------
class TestDescribeAccountPolicies:
    def test_describe_account_policies_success(self, wrapper_and_stubber):
        wrapper, stubber = wrapper_and_stubber
        stubber.add_response(
            "describe_account_policies",
            {
                "accountPolicies": [
                    {
                        "policyName": POLICY_NAME,
                        "policyDocument": json.dumps(
                            {
                                "retentionInDays": 90,
                                "enforcementMode": "RETROACTIVE",
                            }
                        ),
                        "policyType": "RETENTION_POLICY",
                        "scope": "ALL",
                        "selectionCriteria": 'LogGroupNamePrefix="test-"',
                        "accountId": "123456789012",
                        "lastUpdatedTime": 1700000000000,
                    }
                ]
            },
            {"policyType": "RETENTION_POLICY", "policyName": POLICY_NAME},
        )
        with stubber:
            policies = wrapper.describe_account_policies(
                policy_type="RETENTION_POLICY",
                policy_name=POLICY_NAME,
            )
            assert len(policies) == 1
            assert policies[0]["policyName"] == POLICY_NAME

    def test_describe_account_policies_error(self, wrapper_and_stubber):
        wrapper, stubber = wrapper_and_stubber
        stubber.add_client_error(
            "describe_account_policies",
            service_error_code="ResourceNotFoundException",
            service_message="Policy not found.",
            expected_params={
                "policyType": "RETENTION_POLICY",
                "policyName": POLICY_NAME,
            },
        )
        with stubber:
            with pytest.raises(ClientError) as exc_info:
                wrapper.describe_account_policies(
                    policy_type="RETENTION_POLICY",
                    policy_name=POLICY_NAME,
                )
            assert (
                exc_info.value.response["Error"]["Code"]
                == "ResourceNotFoundException"
            )


# ---------------------------------------------------------------------------
# DeleteAccountPolicy
# ---------------------------------------------------------------------------
class TestDeleteAccountPolicy:
    def test_delete_account_policy_success(self, wrapper_and_stubber):
        wrapper, stubber = wrapper_and_stubber
        stubber.add_response(
            "delete_account_policy",
            {},
            {
                "policyName": POLICY_NAME,
                "policyType": "RETENTION_POLICY",
                "dryRun": False,
            },
        )
        with stubber:
            wrapper.delete_account_policy(
                policy_name=POLICY_NAME,
                policy_type="RETENTION_POLICY",
                dry_run=False,
            )

    def test_delete_account_policy_dry_run(self, wrapper_and_stubber):
        wrapper, stubber = wrapper_and_stubber
        stubber.add_response(
            "delete_account_policy",
            {
                "dryRunResult": {
                    "totalMatchedLogGroups": 2,
                    "increasedRetentionLogGroupCount": 1,
                    "decreasedRetentionLogGroupCount": 0,
                    "unchangedRetentionLogGroupCount": 1,
                    "failedAnalysisCount": 0,
                    "topLogGroupsImpacted": [],
                }
            },
            {
                "policyName": POLICY_NAME,
                "policyType": "RETENTION_POLICY",
                "dryRun": True,
            },
        )
        with stubber:
            response = wrapper.delete_account_policy(
                policy_name=POLICY_NAME,
                policy_type="RETENTION_POLICY",
                dry_run=True,
            )
            assert "dryRunResult" in response

    def test_delete_account_policy_error(self, wrapper_and_stubber):
        wrapper, stubber = wrapper_and_stubber
        stubber.add_client_error(
            "delete_account_policy",
            service_error_code="ResourceNotFoundException",
            service_message="Policy not found.",
            expected_params={
                "policyName": POLICY_NAME,
                "policyType": "RETENTION_POLICY",
                "dryRun": False,
            },
        )
        with stubber:
            with pytest.raises(ClientError) as exc_info:
                wrapper.delete_account_policy(
                    policy_name=POLICY_NAME,
                    policy_type="RETENTION_POLICY",
                    dry_run=False,
                )
            assert (
                exc_info.value.response["Error"]["Code"]
                == "ResourceNotFoundException"
            )


# ---------------------------------------------------------------------------
# DeleteLogGroup
# ---------------------------------------------------------------------------
class TestDeleteLogGroup:
    def test_delete_log_group_success(self, wrapper_and_stubber):
        wrapper, stubber = wrapper_and_stubber
        stubber.add_response(
            "delete_log_group",
            {},
            {"logGroupName": LOG_GROUP_NAME},
        )
        with stubber:
            wrapper.delete_log_group(LOG_GROUP_NAME)

    def test_delete_log_group_not_found(self, wrapper_and_stubber):
        wrapper, stubber = wrapper_and_stubber
        stubber.add_client_error(
            "delete_log_group",
            service_error_code="ResourceNotFoundException",
            service_message="Log group not found.",
            expected_params={"logGroupName": LOG_GROUP_NAME},
        )
        with stubber:
            # Should not raise because the wrapper catches ResourceNotFoundException
            wrapper.delete_log_group(LOG_GROUP_NAME)

    def test_delete_log_group_error(self, wrapper_and_stubber):
        wrapper, stubber = wrapper_and_stubber
        stubber.add_client_error(
            "delete_log_group",
            service_error_code="ServiceUnavailableException",
            service_message="Service unavailable.",
            expected_params={"logGroupName": LOG_GROUP_NAME},
        )
        with stubber:
            with pytest.raises(ClientError) as exc_info:
                wrapper.delete_log_group(LOG_GROUP_NAME)
            assert (
                exc_info.value.response["Error"]["Code"]
                == "ServiceUnavailableException"
            )
