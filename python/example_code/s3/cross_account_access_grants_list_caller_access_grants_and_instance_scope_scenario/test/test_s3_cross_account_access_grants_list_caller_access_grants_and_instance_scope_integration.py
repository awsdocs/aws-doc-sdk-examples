# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

"""
Integration tests for the cross-account access grants scenario.

These tests run against real AWS services and require valid credentials
and pre-existing resources. They are marked with @pytest.mark.integ and
are NOT run in offline CI — only after merge.
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from unittest.mock import patch

import boto3
import pytest

from s3_control_access_grants_wrapper import S3AccessGrantsWrapper
from cross_account_access_grants_scenario import CrossAccountAccessGrantsScenario


@pytest.mark.integ
def test_cross_account_access_grants_scenario():
    """
    Runs the full cross-account access grants scenario against real AWS.

    Prerequisites:
        - Two AWS accounts configured.
        - An S3 bucket in Account A.
        - An IAM role in Account A for Access Grants.
        - An IAM principal in Account B as grantee.
        - Environment variables:
            ACCOUNT_A_ID, ACCOUNT_B_ID, S3_BUCKET_NAME,
            IAM_ROLE_ARN, GRANTEE_ARN
    """
    account_a_id = os.environ.get("ACCOUNT_A_ID", "")
    account_b_id = os.environ.get("ACCOUNT_B_ID", "")
    bucket_name = os.environ.get("S3_BUCKET_NAME", "")
    iam_role_arn = os.environ.get("IAM_ROLE_ARN", "")
    grantee_arn = os.environ.get("GRANTEE_ARN", "")

    if not all([account_a_id, account_b_id, bucket_name, iam_role_arn, grantee_arn]):
        pytest.skip(
            "Integration test requires ACCOUNT_A_ID, ACCOUNT_B_ID, "
            "S3_BUCKET_NAME, IAM_ROLE_ARN, and GRANTEE_ARN environment "
            "variables."
        )

    wrapper = S3AccessGrantsWrapper.from_client()
    scenario = CrossAccountAccessGrantsScenario(wrapper=wrapper)

    # Mock all user input so the test runs non-interactively.
    mock_inputs = [
        account_a_id,
        account_b_id,
        bucket_name,
        iam_role_arn,
        grantee_arn,
        "",  # s3_prefix — empty
    ]

    try:
        with patch("builtins.input", side_effect=mock_inputs):
            scenario.run_scenario(
                account_a_id=account_a_id,
                account_b_id=account_b_id,
                bucket_name=bucket_name,
                iam_role_arn=iam_role_arn,
                grantee_arn=grantee_arn,
                grant_permission="READ",
            )
    finally:
        # Cleanup is handled inside run_scenario's finally block,
        # but we add a safety net here.
        try:
            if scenario.access_grant_id:
                wrapper.delete_access_grant(account_a_id, scenario.access_grant_id)
        except Exception:
            pass
        try:
            if scenario.access_grants_location_id:
                wrapper.delete_access_grants_location(
                    account_a_id, scenario.access_grants_location_id
                )
        except Exception:
            pass
        try:
            if scenario.access_grants_instance_arn:
                wrapper.delete_access_grants_instance(account_a_id)
        except Exception:
            pass
