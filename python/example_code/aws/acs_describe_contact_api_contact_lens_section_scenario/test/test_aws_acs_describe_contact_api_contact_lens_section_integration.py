# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

"""
Integration test for the DescribeContact Contact Lens scenario.
Runs the full scenario against real AWS with user input mocked.
Marked with @pytest.mark.integ — only runs after merge, not in pre-PR checks.
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from unittest.mock import patch

import boto3
import pytest

from aws_connect_wrapper import ConnectWrapper
from acs_describe_contact_api_contact_lens_section_scenario import run_scenario


@pytest.mark.integ
def test_scenario_integration():
    """
    Run the full DescribeContact Contact Lens scenario against real AWS.

    Prerequisites (provided via environment or hard-coded for the test account):
    - An active Amazon Connect instance with Contact Lens enabled.
    - A completed contact ID with Contact Lens analytics configured.

    User inputs are mocked to avoid interactive prompts.
    No resources are created, so cleanup is a no-op.
    """
    connect_client = boto3.client("connect")
    wrapper = ConnectWrapper(connect_client)

    try:
        # Discover the first active instance to use for the test.
        instances = wrapper.list_instances()
        active = [
            inst
            for inst in instances
            if inst.get("InstanceStatus") == "ACTIVE"
        ]
        if not active:
            pytest.skip("No active Connect instances found — skipping integ test.")

        instance_id = active[0]["Id"]

        # We need a valid contact ID.  For integration tests the contact ID
        # should be provided via an environment variable.
        contact_id = os.environ.get("CONNECT_CONTACT_ID")
        if not contact_id:
            pytest.skip(
                "CONNECT_CONTACT_ID env var not set — skipping integ test."
            )

        # Mock user input so the scenario runs non-interactively.
        # Answers: select instance 1, provide contact_id.
        mock_inputs = iter(["1", contact_id])

        with patch("builtins.input", lambda prompt="": next(mock_inputs)):
            run_scenario(wrapper)

    finally:
        # DescribeContact is read-only — no cleanup required.
        pass
