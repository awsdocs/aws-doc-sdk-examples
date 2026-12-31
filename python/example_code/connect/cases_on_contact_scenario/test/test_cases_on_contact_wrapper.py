# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

"""
Unit tests for the ConnectWrapper class.
"""

from datetime import datetime, timezone

import boto3
import pytest
from botocore.exceptions import ClientError

from cases_on_contact_wrapper import ConnectWrapper

INSTANCE_ID = "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee"
CONTACT_ID = "11111111-2222-3333-4444-555555555555"
CASES = [
    {"CaseId": "cccccccc-dddd-eeee-ffff-aaaaaaaaaaaa", "CaseReferenceNumber": "R1"}
]
START_TIME = datetime(2024, 6, 1, 0, 0, 0, tzinfo=timezone.utc)
END_TIME = datetime(2024, 6, 7, 23, 59, 59, tzinfo=timezone.utc)


@pytest.fixture(name="client")
def fixture_client():
    return boto3.client("connect", region_name="us-east-1")


def assert_raises_code(error_code, func, *args, **kwargs):
    with pytest.raises(ClientError) as exc_info:
        func(*args, **kwargs)
    assert exc_info.value.response["Error"]["Code"] == error_code


@pytest.mark.parametrize("error_code", [None, "InvalidRequestException"])
def test_list_instances(make_stubber, client, error_code):
    stubber = make_stubber(client)
    wrapper = ConnectWrapper(client)
    instances = [{"Id": INSTANCE_ID, "InstanceStatus": "ACTIVE"}]
    stubber.stub_list_instances(instances, error_code=error_code)

    if error_code is None:
        assert wrapper.list_instances() == instances
    else:
        assert_raises_code(error_code, wrapper.list_instances)


def test_list_instances_multiple_pages(make_stubber, client):
    stubber = make_stubber(client)
    wrapper = ConnectWrapper(client)
    stubber.stub_list_instances([{"Id": "a"}], next_token="token-1")
    stubber.stub_list_instances([{"Id": "b"}], request_token="token-1")

    assert [i["Id"] for i in wrapper.list_instances()] == ["a", "b"]


@pytest.mark.parametrize(
    "error_code",
    [
        None,
        "ResourceNotFoundException",
        "InvalidParameterException",
        "InvalidRequestException",
        "InternalServiceException",
        "ThrottlingException",
    ],
)
def test_describe_contact(make_stubber, client, error_code):
    stubber = make_stubber(client)
    wrapper = ConnectWrapper(client)
    contact = {"Id": CONTACT_ID, "Channel": "VOICE", "Cases": CASES}
    stubber.stub_describe_contact(
        INSTANCE_ID, CONTACT_ID, contact, error_code=error_code
    )

    if error_code is None:
        result = wrapper.describe_contact(INSTANCE_ID, CONTACT_ID)
        assert result["Cases"] == CASES
    else:
        assert_raises_code(
            error_code, wrapper.describe_contact, INSTANCE_ID, CONTACT_ID
        )


def test_describe_contact_without_cases(make_stubber, client):
    stubber = make_stubber(client)
    wrapper = ConnectWrapper(client)
    stubber.stub_describe_contact(INSTANCE_ID, CONTACT_ID, {"Id": CONTACT_ID})

    assert "Cases" not in wrapper.describe_contact(INSTANCE_ID, CONTACT_ID)


@pytest.mark.parametrize(
    "error_code",
    [
        None,
        "InvalidParameterException",
        "InvalidRequestException",
        "ResourceNotFoundException",
        "InternalServiceException",
        "ThrottlingException",
    ],
)
def test_search_contacts(make_stubber, client, error_code):
    stubber = make_stubber(client)
    wrapper = ConnectWrapper(client)
    contacts = [{"Id": CONTACT_ID, "Channel": "VOICE"}]
    stubber.stub_search_contacts(
        INSTANCE_ID, START_TIME, END_TIME, contacts, error_code=error_code
    )

    if error_code is None:
        assert wrapper.search_contacts(INSTANCE_ID, START_TIME, END_TIME) == contacts
    else:
        assert_raises_code(
            error_code, wrapper.search_contacts, INSTANCE_ID, START_TIME, END_TIME
        )


def test_search_contacts_multiple_pages(make_stubber, client):
    stubber = make_stubber(client)
    wrapper = ConnectWrapper(client)
    stubber.stub_search_contacts(
        INSTANCE_ID, START_TIME, END_TIME, [{"Id": "a"}], next_token="token-1"
    )
    stubber.stub_search_contacts(
        INSTANCE_ID, START_TIME, END_TIME, [{"Id": "b"}], request_token="token-1"
    )

    contacts = wrapper.search_contacts(INSTANCE_ID, START_TIME, END_TIME)

    assert [c["Id"] for c in contacts] == ["a", "b"]


def test_search_contacts_stops_at_max_items(make_stubber, client):
    stubber = make_stubber(client)
    wrapper = ConnectWrapper(client)
    # Only one response is stubbed. A second request would fail the test.
    stubber.stub_search_contacts(
        INSTANCE_ID,
        START_TIME,
        END_TIME,
        [{"Id": "a"}],
        max_results=1,
        next_token="token-1",
    )

    contacts = wrapper.search_contacts(INSTANCE_ID, START_TIME, END_TIME, max_items=1)

    assert [c["Id"] for c in contacts] == ["a"]
