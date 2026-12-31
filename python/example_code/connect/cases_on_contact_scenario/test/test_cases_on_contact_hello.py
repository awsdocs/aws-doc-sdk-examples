# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

"""
Unit tests for the Hello Amazon Connect example.
"""

import boto3
import pytest
from botocore.exceptions import ClientError

import cases_on_contact_hello

INSTANCE = {
    "Id": "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee",
    "InstanceAlias": "my-test-instance",
    "InstanceStatus": "ACTIVE",
}


@pytest.fixture(name="connect_client")
def fixture_connect_client(monkeypatch):
    """Makes hello_connect use a client that the tests can stub."""
    client = boto3.client("connect", region_name="us-east-1")
    monkeypatch.setattr(cases_on_contact_hello.boto3, "client", lambda *args, **kwargs: client)
    return client


def test_hello_connect(make_stubber, connect_client, capsys):
    stubber = make_stubber(connect_client)
    stubber.stub_list_instances([INSTANCE])

    cases_on_contact_hello.hello_connect()

    out = capsys.readouterr().out
    assert "my-test-instance" in out
    assert INSTANCE["Id"] in out
    assert "ACTIVE" in out
    assert "Found 1 instance(s)." in out


def test_hello_connect_multiple_pages(make_stubber, connect_client, capsys):
    stubber = make_stubber(connect_client)
    stubber.stub_list_instances([INSTANCE], next_token="token-1")
    stubber.stub_list_instances(
        [{**INSTANCE, "InstanceAlias": "second-instance"}], request_token="token-1"
    )

    cases_on_contact_hello.hello_connect()

    out = capsys.readouterr().out
    assert "my-test-instance" in out
    assert "second-instance" in out
    assert "Found 2 instance(s)." in out


def test_hello_connect_no_instances(make_stubber, connect_client, capsys):
    stubber = make_stubber(connect_client)
    stubber.stub_list_instances([])

    cases_on_contact_hello.hello_connect()

    assert "No Amazon Connect instances found" in capsys.readouterr().out


def test_hello_connect_error(make_stubber, connect_client):
    stubber = make_stubber(connect_client)
    stubber.stub_list_instances([], error_code="InvalidRequestException")

    with pytest.raises(ClientError) as exc_info:
        cases_on_contact_hello.hello_connect()

    assert exc_info.value.response["Error"]["Code"] == "InvalidRequestException"
