# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

"""
Integration test for the SQS DLQ management scenario.
Runs the full scenario against real AWS resources.
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import boto3
import pytest

from sqs_wrapper import SqsWrapper
from sqs_dlq_scenario import SqsDlqScenario


@pytest.mark.integ
def test_sqs_dlq_scenario_integration():
    """
    Runs the full DLQ management scenario against real AWS.
    No user input is required — the scenario is non-interactive.
    """
    sqs_client = boto3.client("sqs")
    sts_client = boto3.client("sts")
    wrapper = SqsWrapper(sqs_client)
    scenario = SqsDlqScenario(wrapper, sts_client)

    # The scenario has its own try/finally for cleanup.
    scenario.run_scenario()
