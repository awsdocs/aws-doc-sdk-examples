# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

"""
Unit tests for the Hello CloudWatch Logs program using botocore.stub.Stubber.
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import boto3
import pytest
from botocore.exceptions import ClientError
from botocore.stub import Stubber

from logs_hello import hello_cloudwatch_logs


class TestHelloCloudWatchLogs:
    def test_hello_success_with_log_group(self, capsys, monkeypatch):
        """Tests the hello function when a log group exists."""
        client = boto3.client("logs", region_name="us-east-1")
        stubber = Stubber(client)
        stubber.add_response(
            "describe_log_groups",
            {
                "logGroups": [
                    {
                        "logGroupName": "my-test-log-group",
                        "creationTime": 1700000000000,
                        "storedBytes": 1024,
                        "arn": "arn:aws:logs:us-east-1:123456789012:log-group:my-test-log-group:*",
                    }
                ]
            },
            {"limit": 1},
        )

        monkeypatch.setattr("logs_hello.boto3", _MockBoto3(client))

        with stubber:
            hello_cloudwatch_logs()

        captured = capsys.readouterr()
        assert "my-test-log-group" in captured.out

    def test_hello_success_no_log_groups(self, capsys, monkeypatch):
        """Tests the hello function when no log groups exist."""
        client = boto3.client("logs", region_name="us-east-1")
        stubber = Stubber(client)
        stubber.add_response(
            "describe_log_groups",
            {"logGroups": []},
            {"limit": 1},
        )

        monkeypatch.setattr("logs_hello.boto3", _MockBoto3(client))

        with stubber:
            hello_cloudwatch_logs()

        captured = capsys.readouterr()
        assert "reachable" in captured.out

    def test_hello_error(self, monkeypatch):
        """Tests the hello function when the service call fails."""
        client = boto3.client("logs", region_name="us-east-1")
        stubber = Stubber(client)
        stubber.add_client_error(
            "describe_log_groups",
            service_error_code="ServiceUnavailableException",
            service_message="Service unavailable.",
            expected_params={"limit": 1},
        )

        monkeypatch.setattr("logs_hello.boto3", _MockBoto3(client))

        with stubber:
            with pytest.raises(ClientError) as exc_info:
                hello_cloudwatch_logs()
            assert (
                exc_info.value.response["Error"]["Code"]
                == "ServiceUnavailableException"
            )


class _MockBoto3:
    """Mock boto3 module that returns a pre-configured client."""

    def __init__(self, client):
        self._client = client

    def client(self, service_name, **kwargs):
        return self._client
