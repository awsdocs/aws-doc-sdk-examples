# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

"""
Unit tests for the Hello CloudWatch Logs program.
"""

import boto3
import pytest
from botocore.exceptions import ClientError

from logs_hello import hello_cloudwatch_logs


def _use_client(monkeypatch, client):
    """Makes the Hello program use the stubbed client."""
    monkeypatch.setattr(boto3, "client", lambda *args, **kwargs: client)


def test_hello_with_log_group(make_stubber, monkeypatch, capsys):
    client = boto3.client("logs")
    stubber = make_stubber(client)
    stubber.add_response(
        "describe_log_groups",
        {"logGroups": [{"logGroupName": "my-test-log-group"}]},
        {"limit": 1},
    )
    _use_client(monkeypatch, client)

    hello_cloudwatch_logs()

    assert "my-test-log-group" in capsys.readouterr().out


def test_hello_no_log_groups(make_stubber, monkeypatch, capsys):
    client = boto3.client("logs")
    stubber = make_stubber(client)
    stubber.add_response("describe_log_groups", {"logGroups": []}, {"limit": 1})
    _use_client(monkeypatch, client)

    hello_cloudwatch_logs()

    assert "reachable" in capsys.readouterr().out


def test_hello_error(make_stubber, monkeypatch):
    client = boto3.client("logs")
    stubber = make_stubber(client)
    stubber.add_client_error(
        "describe_log_groups",
        service_error_code="ServiceUnavailableException",
        expected_params={"limit": 1},
    )
    _use_client(monkeypatch, client)

    with pytest.raises(ClientError) as exc_info:
        hello_cloudwatch_logs()
    assert exc_info.value.response["Error"]["Code"] == "ServiceUnavailableException"
