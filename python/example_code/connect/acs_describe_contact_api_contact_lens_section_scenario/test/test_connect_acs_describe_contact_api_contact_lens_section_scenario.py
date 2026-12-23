# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

"""
Unit tests for run_scenario in the DescribeContact Contact Lens scenario.
Every AWS call is stubbed with botocore.stub.Stubber and user input is mocked,
so no real AWS credentials are needed.
"""

from datetime import datetime, timezone
from unittest.mock import patch

import boto3
import pytest
from botocore.stub import Stubber

from connect_wrapper import ConnectWrapper
from acs_describe_contact_api_contact_lens_section_scenario import run_scenario

INSTANCE_ID = "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee"
OTHER_INSTANCE_ID = "ffffffff-1111-2222-3333-444444444444"
CONTACT_ID = "12345678-abcd-ef01-2345-abcdef012345"
NOW = datetime(2025, 6, 15, 12, 0, 0, tzinfo=timezone.utc)

FULL_CONFIGURATION = {
    "Enabled": True,
    "LanguageLocale": "en-US",
    "RedactionConfiguration": {
        "Behavior": "Enable",
        "Policy": "RedactedAndOriginal",
        "Entities": ["NAME", "CREDIT_DEBIT_NUMBER"],
        "MaskMode": "PII",
    },
    "SentimentConfiguration": {"Behavior": "Enable"},
    "SummaryConfiguration": {"SummaryModes": ["PostContact"]},
    "ChannelConfiguration": {"AnalyticsModes": ["ContactLens"]},
}


def instance_summary(instance_id: str, alias: str, status: str = "ACTIVE") -> dict:
    return {
        "Id": instance_id,
        "Arn": f"arn:aws:connect:us-east-1:123456789012:instance/{instance_id}",
        "IdentityManagementType": "CONNECT_MANAGED",
        "InstanceAlias": alias,
        "CreatedTime": NOW,
        "InstanceStatus": status,
    }


def describe_contact_response(configuration=None) -> dict:
    contact = {
        "Arn": (
            "arn:aws:connect:us-east-1:123456789012:instance/"
            f"{INSTANCE_ID}/contact/{CONTACT_ID}"
        ),
        "Id": CONTACT_ID,
        "InitiationMethod": "API",
        "Channel": "CHAT",
        "InitiationTimestamp": NOW,
    }
    if configuration is not None:
        contact["ContactLens"] = {
            "ConversationalAnalytics": {"Configuration": configuration}
        }
    return {"Contact": contact}


@pytest.fixture
def stubbed():
    """Yields a ConnectWrapper and the Stubber for its client."""
    client = boto3.client("connect", region_name="us-east-1")
    stubber = Stubber(client)
    stubber.activate()
    yield ConnectWrapper(client), stubber
    stubber.assert_no_pending_responses()
    stubber.deactivate()


def run_with_inputs(wrapper: ConnectWrapper, answers: list) -> None:
    inputs = iter(answers)
    with patch("builtins.input", lambda prompt="": next(inputs)):
        run_scenario(wrapper)


def test_happy_path_single_instance(stubbed, capsys):
    wrapper, stubber = stubbed
    stubber.add_response(
        "list_instances",
        {"InstanceSummaryList": [instance_summary(INSTANCE_ID, "test-instance")]},
        {},
    )
    stubber.add_response(
        "describe_contact",
        describe_contact_response(FULL_CONFIGURATION),
        {"InstanceId": INSTANCE_ID, "ContactId": CONTACT_ID},
    )

    # Only one active instance, so the scenario asks only for the contact ID.
    run_with_inputs(wrapper, [CONTACT_ID])

    out = capsys.readouterr().out
    assert f"Using the only available instance: {INSTANCE_ID}" in out
    assert "Analytics Enabled  : True" in out
    assert "Language Locale    : en-US" in out
    assert "Entities  : NAME, CREDIT_DEBIT_NUMBER" in out
    assert "Sentiment Behavior : Enable" in out
    assert "Summary Modes      : PostContact" in out
    assert "Analytics Modes    : ContactLens" in out
    assert "Scenario complete!" in out


def test_selects_instance_from_several(stubbed, capsys):
    wrapper, stubber = stubbed
    stubber.add_response(
        "list_instances",
        {
            "InstanceSummaryList": [
                instance_summary(OTHER_INSTANCE_ID, "first"),
                instance_summary(INSTANCE_ID, "second"),
                instance_summary(
                    "99999999-0000-0000-0000-000000000000", "gone", "CREATION_FAILED"
                ),
            ]
        },
        {},
    )
    stubber.add_response(
        "describe_contact",
        describe_contact_response(FULL_CONFIGURATION),
        {"InstanceId": INSTANCE_ID, "ContactId": CONTACT_ID},
    )

    # An out-of-range choice and a non-number are rejected before "2".
    run_with_inputs(wrapper, ["5", "abc", "2", CONTACT_ID])

    out = capsys.readouterr().out
    assert "Found 2 active Connect instance(s)" in out
    assert "Invalid selection. Please try again." in out
    assert "Please enter a number." in out
    assert "Scenario complete!" in out


def test_unset_values_show_na(stubbed, capsys):
    wrapper, stubber = stubbed
    stubber.add_response(
        "list_instances",
        {"InstanceSummaryList": [instance_summary(INSTANCE_ID, "test-instance")]},
        {},
    )
    stubber.add_response(
        "describe_contact",
        describe_contact_response({"Enabled": True, "LanguageLocale": "en-US"}),
        {"InstanceId": INSTANCE_ID, "ContactId": CONTACT_ID},
    )

    run_with_inputs(wrapper, [CONTACT_ID])

    out = capsys.readouterr().out
    assert "Sentiment Behavior : N/A" in out
    assert "Redaction Policy   : N/A" in out
    assert "Summary Modes      : None configured" in out
    assert ": None\n" not in out


def test_contact_without_contact_lens(stubbed, capsys):
    wrapper, stubber = stubbed
    stubber.add_response(
        "list_instances",
        {"InstanceSummaryList": [instance_summary(INSTANCE_ID, "test-instance")]},
        {},
    )
    stubber.add_response(
        "describe_contact",
        describe_contact_response(None),
        {"InstanceId": INSTANCE_ID, "ContactId": CONTACT_ID},
    )

    run_with_inputs(wrapper, [CONTACT_ID])

    out = capsys.readouterr().out
    assert "No Contact Lens analytics configuration found" in out
    assert "Scenario complete!" not in out


def test_contact_not_found(stubbed, capsys):
    wrapper, stubber = stubbed
    stubber.add_response(
        "list_instances",
        {"InstanceSummaryList": [instance_summary(INSTANCE_ID, "test-instance")]},
        {},
    )
    stubber.add_client_error(
        "describe_contact",
        service_error_code="ResourceNotFoundException",
        service_message="The contact was not found.",
        expected_params={"InstanceId": INSTANCE_ID, "ContactId": CONTACT_ID},
    )

    run_with_inputs(wrapper, [CONTACT_ID])

    out = capsys.readouterr().out
    assert f"Contact '{CONTACT_ID}' or instance '{INSTANCE_ID}' was not found" in out
    assert "Scenario complete!" not in out


def test_no_contact_id_entered(stubbed, capsys):
    wrapper, stubber = stubbed
    stubber.add_response(
        "list_instances",
        {"InstanceSummaryList": [instance_summary(INSTANCE_ID, "test-instance")]},
        {},
    )

    # No describe_contact response is queued, so a call would fail the test.
    run_with_inputs(wrapper, [""])

    assert "No contact ID provided. Exiting." in capsys.readouterr().out


def test_no_active_instances(stubbed, capsys):
    wrapper, stubber = stubbed
    stubber.add_response(
        "list_instances",
        {
            "InstanceSummaryList": [
                instance_summary(INSTANCE_ID, "old", "CREATION_FAILED")
            ]
        },
        {},
    )

    run_with_inputs(wrapper, [])

    assert "No ACTIVE Amazon Connect instances found" in capsys.readouterr().out


def test_no_instances(stubbed, capsys):
    wrapper, stubber = stubbed
    stubber.add_response("list_instances", {"InstanceSummaryList": []}, {})

    run_with_inputs(wrapper, [])

    assert "No Amazon Connect instances found" in capsys.readouterr().out


def test_list_instances_error(stubbed, capsys):
    wrapper, stubber = stubbed
    stubber.add_client_error(
        "list_instances",
        service_error_code="AccessDeniedException",
        service_message="Access denied.",
        expected_params={},
    )

    run_with_inputs(wrapper, [])

    assert "Could not list Amazon Connect instances" in capsys.readouterr().out
