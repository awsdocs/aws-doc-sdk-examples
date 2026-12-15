# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

"""
Integration test for the Cases on Contact scenario.

Marked with @pytest.mark.integ — only runs against real AWS after merge,
not during the offline pre-PR check.

User input is mocked so the test runs without human interaction.
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from unittest.mock import patch

import boto3
import pytest

from connect_wrapper import ConnectWrapper
from cases_on_contact_scenario import CasesOnContactScenario


@pytest.mark.integ
def test_cases_on_contact_scenario_integration():
    """
    Runs the full Cases on Contact scenario against a real AWS account.
    User input is mocked (no ContactId supplied, forcing a search).
    Cleanup is not needed (read-only operations) but we wrap in try/finally
    for safety.
    """
    connect_client = boto3.client("connect")
    wrapper = ConnectWrapper(connect_client)
    scenario = CasesOnContactScenario(wrapper)
    try:
        # Mock user input: press Enter to skip ContactId prompt, triggering search.
        with patch("builtins.input", return_value=""):
            scenario.run()
    finally:
        # No cleanup required — all operations are read-only.
        pass
