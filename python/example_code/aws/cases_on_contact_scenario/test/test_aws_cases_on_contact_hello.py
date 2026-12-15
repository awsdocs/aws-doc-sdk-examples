# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

"""
Unit tests for the Hello Amazon Connect example using botocore.stub.Stubber.
Every AWS call is stubbed; no real AWS credentials are needed.
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from datetime import datetime, timezone
from unittest.mock import patch

import boto3
import pytest
from botocore.stub import Stubber

from aws_hello import hello_connect

# ---------------------------------------------------------------------------
# Constraint-valid fixture constants
# ---------------------------------------------------------------------------
INSTANCE_ID = "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee"
INSTANCE_ARN = (
    "arn:aws:connect:us-east-1:123456789012:instance/"
    "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee"
)
SERVICE_ROLE = (
    "arn:aws:iam::123456789012:role/aws-service-role/"
    "connect.amazonaws.com/AWSServiceRoleForAmazonConnect"
)
CREATED_TIME = datetime(2024, 1, 15, 12, 0, 0, tzinfo=timezone.utc)


class TestHelloConnect:
    """Unit tests for the hello_connect function."""

    def test_hello_connect_success(self, capsys):
        """hello_connect lists instances and prints output."""
        client = boto3.client("connect", region_name="us-east-1")
        stubber = Stubber(client)
        stubber.add_response(
            "list_instances",
            {
                "InstanceSummaryList": [
                    {
                        "Id": INSTANCE_ID,
                        "Arn": INSTANCE_ARN,
                        "IdentityManagementType": "CONNECT_MANAGED",
                        "InstanceAlias": "my-test-instance",
                        "CreatedTime": CREATED_TIME,
                        "ServiceRole": SERVICE_ROLE,
                        "InstanceStatus": "ACTIVE",
                        "InboundCallsEnabled": True,
                        "OutboundCallsEnabled": True,
                    }
                ],
            },
            expected_params={},
        )
        stubber.activate()
        try:
            with patch("aws_hello.boto3") as mock_boto3:
                mock_boto3.client.return_value = client
                hello_connect()
            captured = capsys.readouterr()
            assert "my-test-instance" in captured.out
            assert INSTANCE_ID in captured.out
            assert "ACTIVE" in captured.out
        finally:
            stubber.deactivate()
            stubber.assert_no_pending_responses()

    def test_hello_connect_no_instances(self, capsys):
        """hello_connect handles empty instance list."""
        client = boto3.client("connect", region_name="us-east-1")
        stubber = Stubber(client)
        stubber.add_response(
            "list_instances",
            {"InstanceSummaryList": []},
            expected_params={},
        )
        stubber.activate()
        try:
            with patch("aws_hello.boto3") as mock_boto3:
                mock_boto3.client.return_value = client
                hello_connect()
            captured = capsys.readouterr()
            assert "No Amazon Connect instances found" in captured.out
        finally:
            stubber.deactivate()
            stubber.assert_no_pending_responses()

    def test_hello_connect_error(self):
        """hello_connect raises ClientError on InvalidRequestException."""
        client = boto3.client("connect", region_name="us-east-1")
        stubber = Stubber(client)
        stubber.add_client_error(
            "list_instances",
            service_error_code="InvalidRequestException",
            service_message="The request is not valid.",
        )
        stubber.activate()
        try:
            with patch("aws_hello.boto3") as mock_boto3:
                mock_boto3.client.return_value = client
                with pytest.raises(Exception) as exc_info:
                    hello_connect()
                assert (
                    exc_info.value.response["Error"]["Code"]
                    == "InvalidRequestException"
                )
        finally:
            stubber.deactivate()
