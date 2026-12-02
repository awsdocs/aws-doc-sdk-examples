# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

"""
Unit tests for the Hello Amazon Connect program (connect_hello.py).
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

# ---------------------------------------------------------------------------
# Constraint-valid fixture constants
# ---------------------------------------------------------------------------
INSTANCE_ID = "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee"
INSTANCE_ARN = f"arn:aws:connect:us-east-1:123456789012:instance/{INSTANCE_ID}"
NOW = datetime(2025, 6, 15, 12, 0, 0, tzinfo=timezone.utc)


def _make_list_instances_response(count: int = 1) -> dict:
    """Build a valid ListInstances response with *count* instances."""
    instances = list()
    for i in range(count):
        iid = f"aaaaaaaa-bbbb-cccc-dddd-{str(i).zfill(12)}"
        instances.append(
            {
                "Id": iid,
                "Arn": f"arn:aws:connect:us-east-1:123456789012:instance/{iid}",
                "IdentityManagementType": "CONNECT_MANAGED",
                "InstanceAlias": f"test-instance-{i}",
                "CreatedTime": NOW,
                "ServiceRole": "arn:aws:iam::123456789012:role/connect-role",
                "InstanceStatus": "ACTIVE",
                "InboundCallsEnabled": True,
                "OutboundCallsEnabled": True,
                "InstanceAccessUrl": f"https://test-instance-{i}.my.connect.aws",
            }
        )
    return {"InstanceSummaryList": instances}


class TestHelloConnectSuccess:
    def test_hello_lists_instances(self, capsys):
        """hello_connect lists instances and prints them."""
        client = boto3.client("connect", region_name="us-east-1")
        stubber = Stubber(client)

        stubber.add_response(
            "list_instances",
            _make_list_instances_response(count=2),
            {},
        )
        stubber.activate()

        with patch("connect_hello.boto3") as mock_boto3:
            mock_boto3.client.return_value = client
            from connect_hello import hello_connect

            hello_connect()

        captured = capsys.readouterr()
        assert "Hello, Amazon Connect!" in captured.out
        assert "test-instance-0" in captured.out
        assert "test-instance-1" in captured.out
        assert "Total instances: 2" in captured.out

        stubber.deactivate()

    def test_hello_no_instances(self, capsys):
        """hello_connect handles zero instances gracefully."""
        client = boto3.client("connect", region_name="us-east-1")
        stubber = Stubber(client)

        stubber.add_response(
            "list_instances",
            {"InstanceSummaryList": []},
            {},
        )
        stubber.activate()

        with patch("connect_hello.boto3") as mock_boto3:
            mock_boto3.client.return_value = client
            from connect_hello import hello_connect

            hello_connect()

        captured = capsys.readouterr()
        assert "No Amazon Connect instances found" in captured.out

        stubber.deactivate()


class TestHelloConnectError:
    def test_hello_client_error(self):
        """hello_connect raises ClientError on API failure."""
        client = boto3.client("connect", region_name="us-east-1")
        stubber = Stubber(client)

        stubber.add_client_error(
            "list_instances",
            service_error_code="InternalServiceException",
            service_message="Internal error.",
        )
        stubber.activate()

        with patch("connect_hello.boto3") as mock_boto3:
            mock_boto3.client.return_value = client
            from connect_hello import hello_connect

            with pytest.raises(Exception) as exc_info:
                hello_connect()

            assert (
                exc_info.value.response["Error"]["Code"]
                == "InternalServiceException"
            )

        stubber.deactivate()
