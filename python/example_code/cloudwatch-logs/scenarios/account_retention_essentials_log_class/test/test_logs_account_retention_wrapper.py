# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

"""
Unit tests for CloudWatchLogsWrapper.
"""

import json

import boto3
import pytest
from botocore.exceptions import ClientError

from logs_wrapper import CloudWatchLogsWrapper

LOG_GROUP_NAME = "test-log-group-name"
LOG_STREAM_NAME = "test-log-stream-name"
POLICY_NAME = "test-retention-policy"
POLICY_TYPE = "RETENTION_POLICY"
LOG_GROUP_PREFIX = "test-"
SELECTION_CRITERIA = 'LogGroupNamePrefix="test-"'
POLICY_DOCUMENT = json.dumps({"retentionInDays": 90, "enforcementMode": "RETROACTIVE"})

ACCOUNT_POLICY = {
    "policyName": POLICY_NAME,
    "policyDocument": POLICY_DOCUMENT,
    "policyType": POLICY_TYPE,
    "scope": "ALL",
    "selectionCriteria": SELECTION_CRITERIA,
    "accountId": "123456789012",
    "lastUpdatedTime": 1700000000000,
}

DRY_RUN_RESULT = {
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


@pytest.fixture(name="stubbed_wrapper")
def fixture_stubbed_wrapper(make_stubber):
    """Returns a wrapper that uses a stubbed client, and the stubber."""
    client = boto3.client("logs")
    stubber = make_stubber(client)
    return CloudWatchLogsWrapper(client), stubber


@pytest.mark.parametrize("log_group_class", [None, "STANDARD", "INFREQUENT_ACCESS"])
@pytest.mark.parametrize("error_code", [None, "ResourceAlreadyExistsException"])
def test_create_log_group(stubbed_wrapper, log_group_class, error_code):
    wrapper, stubber = stubbed_wrapper
    stubber.stub_create_log_group(LOG_GROUP_NAME, log_group_class, error_code)

    # An existing log group is not an error.
    wrapper.create_log_group(LOG_GROUP_NAME, log_group_class)


def test_create_log_group_error(stubbed_wrapper):
    wrapper, stubber = stubbed_wrapper
    stubber.stub_create_log_group(
        LOG_GROUP_NAME, "STANDARD", "ServiceUnavailableException"
    )

    with pytest.raises(ClientError) as exc_info:
        wrapper.create_log_group(LOG_GROUP_NAME, "STANDARD")
    assert exc_info.value.response["Error"]["Code"] == "ServiceUnavailableException"


@pytest.mark.parametrize("error_code", [None, "ResourceAlreadyExistsException"])
def test_create_log_stream(stubbed_wrapper, error_code):
    wrapper, stubber = stubbed_wrapper
    stubber.stub_create_log_stream(LOG_GROUP_NAME, LOG_STREAM_NAME, error_code)

    # An existing log stream is not an error.
    wrapper.create_log_stream(LOG_GROUP_NAME, LOG_STREAM_NAME)


def test_create_log_stream_error(stubbed_wrapper):
    wrapper, stubber = stubbed_wrapper
    stubber.stub_create_log_stream(
        LOG_GROUP_NAME, LOG_STREAM_NAME, "ServiceUnavailableException"
    )

    with pytest.raises(ClientError) as exc_info:
        wrapper.create_log_stream(LOG_GROUP_NAME, LOG_STREAM_NAME)
    assert exc_info.value.response["Error"]["Code"] == "ServiceUnavailableException"


def test_put_log_events(stubbed_wrapper):
    wrapper, stubber = stubbed_wrapper
    stubber.stub_put_log_events(
        LOG_GROUP_NAME, LOG_STREAM_NAME, next_sequence_token="token123"
    )

    response = wrapper.put_log_events(
        LOG_GROUP_NAME, LOG_STREAM_NAME, ["Log message 1", "Log message 2"]
    )

    assert response["nextSequenceToken"] == "token123"


def test_put_log_events_error(stubbed_wrapper):
    wrapper, stubber = stubbed_wrapper
    stubber.stub_put_log_events(
        LOG_GROUP_NAME, LOG_STREAM_NAME, error_code="InvalidParameterException"
    )

    with pytest.raises(ClientError) as exc_info:
        wrapper.put_log_events(LOG_GROUP_NAME, LOG_STREAM_NAME, ["Log message 1"])
    assert exc_info.value.response["Error"]["Code"] == "InvalidParameterException"


def test_put_retention_policy(stubbed_wrapper):
    wrapper, stubber = stubbed_wrapper
    stubber.stub_put_retention_policy(LOG_GROUP_NAME, 365)

    wrapper.put_retention_policy(LOG_GROUP_NAME, 365)


def test_put_retention_policy_error(stubbed_wrapper):
    wrapper, stubber = stubbed_wrapper
    stubber.stub_put_retention_policy(
        LOG_GROUP_NAME, 365, error_code="ResourceNotFoundException"
    )

    with pytest.raises(ClientError) as exc_info:
        wrapper.put_retention_policy(LOG_GROUP_NAME, 365)
    assert exc_info.value.response["Error"]["Code"] == "ResourceNotFoundException"


def test_describe_log_groups(stubbed_wrapper):
    wrapper, stubber = stubbed_wrapper
    log_groups = [
        {
            "logGroupName": LOG_GROUP_NAME,
            "creationTime": 1700000000000,
            "retentionInDays": 90,
            "storedBytes": 1024,
        }
    ]
    stubber.stub_describe_log_groups(LOG_GROUP_PREFIX, log_groups)

    result = wrapper.describe_log_groups(log_group_name_prefix=LOG_GROUP_PREFIX)

    assert result == log_groups


def test_describe_log_groups_error(stubbed_wrapper):
    wrapper, stubber = stubbed_wrapper
    stubber.stub_describe_log_groups(
        LOG_GROUP_PREFIX, error_code="InvalidParameterException"
    )

    with pytest.raises(ClientError) as exc_info:
        wrapper.describe_log_groups(log_group_name_prefix=LOG_GROUP_PREFIX)
    assert exc_info.value.response["Error"]["Code"] == "InvalidParameterException"


@pytest.mark.parametrize(
    "dry_run,response",
    [
        (False, {"accountPolicy": ACCOUNT_POLICY}),
        (True, {"dryRunResult": DRY_RUN_RESULT}),
    ],
)
def test_put_account_policy(stubbed_wrapper, dry_run, response):
    wrapper, stubber = stubbed_wrapper
    stubber.stub_put_account_policy(
        POLICY_NAME,
        POLICY_DOCUMENT,
        POLICY_TYPE,
        SELECTION_CRITERIA,
        dry_run,
        response,
    )

    result = wrapper.put_account_policy(
        POLICY_NAME, POLICY_DOCUMENT, POLICY_TYPE, SELECTION_CRITERIA, dry_run
    )

    for key, value in response.items():
        assert result[key] == value


def test_put_account_policy_error(stubbed_wrapper):
    wrapper, stubber = stubbed_wrapper
    stubber.stub_put_account_policy(
        POLICY_NAME,
        POLICY_DOCUMENT,
        POLICY_TYPE,
        error_code="InvalidParameterException",
    )

    with pytest.raises(ClientError) as exc_info:
        wrapper.put_account_policy(POLICY_NAME, POLICY_DOCUMENT, POLICY_TYPE)
    assert exc_info.value.response["Error"]["Code"] == "InvalidParameterException"


def test_describe_account_policies(stubbed_wrapper):
    wrapper, stubber = stubbed_wrapper
    stubber.stub_describe_account_policies(POLICY_TYPE, POLICY_NAME, [ACCOUNT_POLICY])

    policies = wrapper.describe_account_policies(POLICY_TYPE, POLICY_NAME)

    assert policies == [ACCOUNT_POLICY]


def test_describe_account_policies_error(stubbed_wrapper):
    wrapper, stubber = stubbed_wrapper
    stubber.stub_describe_account_policies(
        POLICY_TYPE, POLICY_NAME, error_code="ResourceNotFoundException"
    )

    with pytest.raises(ClientError) as exc_info:
        wrapper.describe_account_policies(POLICY_TYPE, POLICY_NAME)
    assert exc_info.value.response["Error"]["Code"] == "ResourceNotFoundException"


@pytest.mark.parametrize(
    "dry_run,response", [(False, None), (True, {"dryRunResult": DRY_RUN_RESULT})]
)
def test_delete_account_policy(stubbed_wrapper, dry_run, response):
    wrapper, stubber = stubbed_wrapper
    stubber.stub_delete_account_policy(POLICY_NAME, POLICY_TYPE, dry_run, response)

    result = wrapper.delete_account_policy(POLICY_NAME, POLICY_TYPE, dry_run)

    assert ("dryRunResult" in result) == dry_run


def test_delete_account_policy_error(stubbed_wrapper):
    wrapper, stubber = stubbed_wrapper
    stubber.stub_delete_account_policy(
        POLICY_NAME, POLICY_TYPE, error_code="ResourceNotFoundException"
    )

    with pytest.raises(ClientError) as exc_info:
        wrapper.delete_account_policy(POLICY_NAME, POLICY_TYPE)
    assert exc_info.value.response["Error"]["Code"] == "ResourceNotFoundException"


@pytest.mark.parametrize("error_code", [None, "ResourceNotFoundException"])
def test_delete_log_group(stubbed_wrapper, error_code):
    wrapper, stubber = stubbed_wrapper
    stubber.stub_delete_log_group(LOG_GROUP_NAME, error_code)

    # A log group that is already gone is not an error.
    wrapper.delete_log_group(LOG_GROUP_NAME)


def test_delete_log_group_error(stubbed_wrapper):
    wrapper, stubber = stubbed_wrapper
    stubber.stub_delete_log_group(LOG_GROUP_NAME, "ServiceUnavailableException")

    with pytest.raises(ClientError) as exc_info:
        wrapper.delete_log_group(LOG_GROUP_NAME)
    assert exc_info.value.response["Error"]["Code"] == "ServiceUnavailableException"
