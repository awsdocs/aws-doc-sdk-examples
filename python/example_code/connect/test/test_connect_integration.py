# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

"""
Integration test for the Amazon Connect Basics scenario.

This test runs the full scenario against real AWS resources.
It is marked with @pytest.mark.integ and should only be run after merge.
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest
import boto3

from connect_wrapper import ConnectWrapper
from scenario_connect_basics import ConnectScenario


@pytest.mark.integ
def test_connect_basics_scenario_integration():
    """Runs the full Connect Basics scenario against real AWS."""
    connect_client = boto3.client("connect")
    wrapper = ConnectWrapper(connect_client)
    scenario = ConnectScenario(wrapper)

    try:
        scenario.run_scenario()
    finally:
        # Cleanup is already handled inside run_scenario's finally block.
        # This outer try/finally is a safety net.
        if scenario.instance_id:
            try:
                wrapper.delete_instance(scenario.instance_id)
            except Exception:
                pass
