# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

"""
Integration test for the CloudWatch Logs account-level retention scenario.
Runs against real AWS resources. Marked with @pytest.mark.integ.
"""

from unittest.mock import patch

import pytest

from logs_wrapper import CloudWatchLogsWrapper
from logs_scenario import AccountRetentionScenario


@pytest.mark.integ
def test_account_retention_scenario_integration():
    """
    Runs the full account-level retention scenario against real AWS resources.
    User input is mocked (Enter key presses). The scenario cleans up after itself.
    """
    wrapper = CloudWatchLogsWrapper.from_client()
    scenario = AccountRetentionScenario(wrapper)

    with patch("builtins.input", return_value=""):
        scenario.run_scenario()
