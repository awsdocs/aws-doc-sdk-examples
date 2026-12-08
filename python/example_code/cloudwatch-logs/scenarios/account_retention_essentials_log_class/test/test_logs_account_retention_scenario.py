# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

"""
Unit tests for the cleanup behavior of AccountRetentionScenario.
"""

import boto3
import pytest

from logs_scenario import (
    ESSENTIALS_LOG_GROUP,
    LOG_GROUP_PREFIX,
    POLICY_NAME,
    STANDARD_LOG_GROUP,
    AccountRetentionScenario,
)
from logs_wrapper import CloudWatchLogsWrapper


@pytest.fixture(name="stubbed_scenario")
def fixture_stubbed_scenario(make_stubber):
    """Returns a scenario that uses a stubbed client, and the stubber."""
    client = boto3.client("logs")
    stubber = make_stubber(client)
    return AccountRetentionScenario(CloudWatchLogsWrapper(client)), stubber


def test_cleanup(stubbed_scenario):
    scenario, stubber = stubbed_scenario
    stubber.stub_delete_log_group(STANDARD_LOG_GROUP)
    stubber.stub_delete_log_group(ESSENTIALS_LOG_GROUP)
    stubber.stub_describe_log_groups(LOG_GROUP_PREFIX)

    scenario._cleanup()


def test_cleanup_deletes_leftover_policy(stubbed_scenario):
    scenario, stubber = stubbed_scenario
    scenario.policy_created = True
    stubber.stub_delete_account_policy(POLICY_NAME, "RETENTION_POLICY")
    stubber.stub_delete_log_group(STANDARD_LOG_GROUP)
    stubber.stub_delete_log_group(ESSENTIALS_LOG_GROUP)
    stubber.stub_describe_log_groups(LOG_GROUP_PREFIX)

    scenario._cleanup()

    assert not scenario.policy_created


def test_cleanup_continues_after_delete_error(stubbed_scenario):
    scenario, stubber = stubbed_scenario
    stubber.stub_delete_log_group(STANDARD_LOG_GROUP, "ServiceUnavailableException")
    # The second log group is still deleted, and the cleanup is still verified.
    stubber.stub_delete_log_group(ESSENTIALS_LOG_GROUP)
    stubber.stub_describe_log_groups(LOG_GROUP_PREFIX)

    scenario._cleanup()
