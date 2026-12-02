# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

"""
Unit tests for the ConnectWrapper class using botocore.stub.Stubber.
Every AWS call is stubbed; no real AWS credentials are needed.
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from datetime import datetime, timezone

import boto3
import pytest
from botocore.stub import Stubber

from aws_connect_wrapper import ConnectWrapper

# ---------------------------------------------------------------------------
# Constraint-valid fixture constants
# ---------------------------------------------------------------------------
INSTANCE_ID = "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee"  # 1-100 chars
CONTACT_ID = "12345678-abcd-ef01-2345-abcdef012345"  # 1-256 chars
CONTACT_ARN = (
    "arn:aws:connect:us-east-1:123456789012:instance/"
    f"{INSTANCE_ID}/contact/{CONTACT_ID}"
)
INSTANCE_ARN = f"arn:aws:connect:us-east-1:123456789012:instance/{INSTANCE_ID}"
NOW = datetime(2025, 6, 15, 12, 0, 0, tzinfo=timezone.utc)


def _make_describe_contact_response(include_contact_lens: bool = True) -> dict:
    """Build a valid DescribeContact response dict."""
    contact = {
        "Arn": CONTACT_ARN,
        "Id": CONTACT_ID,
        "InitiationMethod": "INBOUND",
        "Channel": "VOICE",
        "InitiationTimestamp": NOW,
        "LastUpdateTimestamp": NOW,
    }
    if include_contact_lens:
        contact["ContactLens"] = {
            "ConversationalAnalytics": {
                "Configuration": {
                    "Enabled": True,
                    "LanguageLocale": "en-US",
                    "LanguageLocales": ["en-US"],
                    "RedactionConfiguration": {
                        "Behavior": "Enable",
                        "Policy": "RedactedAndOriginal",
                        "Entities": ["NAME", "CREDIT_DEBIT_NUMBER"],
                        "MaskMode": "PII",
                    },
                    "SentimentConfiguration": {
                        "Behavior": "Enable",
                    },
                    "SummaryConfiguration": {
                        "SummaryModes": ["PostContact"],
                    },
                    "ChannelConfiguration": {
                        "AnalyticsModes": ["PostCall"],
                    },
                },
            }
        }
    return {"Contact": contact}


def _make_list_instances_response() -> dict:
    """Build a valid ListInstances response dict."""
    return {
        "InstanceSummaryList": [
            {
                "Id": INSTANCE_ID,
                "Arn": INSTANCE_ARN,
                "IdentityManagementType": "CONNECT_MANAGED",
                "InstanceAlias": "my-test-instance",
                "CreatedTime": NOW,
                "ServiceRole": "arn:aws:iam::123456789012:role/connect-role",
                "InstanceStatus": "ACTIVE",
                "InboundCallsEnabled": True,
                "OutboundCallsEnabled": True,
                "InstanceAccessUrl": "https://my-test-instance.my.connect.aws",
            }
        ],
    }


# ---------------------------------------------------------------------------
# describe_contact – success
# ---------------------------------------------------------------------------
class TestDescribeContactSuccess:
    def test_returns_contact_with_analytics(self):
        client = boto3.client("connect", region_name="us-east-1")
        stubber = Stubber(client)

        expected_params = {
            "InstanceId": INSTANCE_ID,
            "ContactId": CONTACT_ID,
        }
        stubber.add_response(
            "describe_contact",
            _make_describe_contact_response(include_contact_lens=True),
            expected_params,
        )
        stubber.activate()

        wrapper = ConnectWrapper(client)
        contact = wrapper.describe_contact(INSTANCE_ID, CONTACT_ID)

        assert contact["Id"] == CONTACT_ID
        assert contact["Channel"] == "VOICE"
        assert "ContactLens" in contact
        config = contact["ContactLens"]["ConversationalAnalytics"]["Configuration"]
        assert config["Enabled"] is True
        assert config["LanguageLocale"] == "en-US"

        stubber.deactivate()

    def test_returns_contact_without_analytics(self):
        client = boto3.client("connect", region_name="us-east-1")
        stubber = Stubber(client)

        expected_params = {
            "InstanceId": INSTANCE_ID,
            "ContactId": CONTACT_ID,
        }
        stubber.add_response(
            "describe_contact",
            _make_describe_contact_response(include_contact_lens=False),
            expected_params,
        )
        stubber.activate()

        wrapper = ConnectWrapper(client)
        contact = wrapper.describe_contact(INSTANCE_ID, CONTACT_ID)

        assert contact["Id"] == CONTACT_ID
        assert "ContactLens" not in contact

        stubber.deactivate()


# ---------------------------------------------------------------------------
# describe_contact – error
# ---------------------------------------------------------------------------
class TestDescribeContactError:
    def test_resource_not_found(self):
        client = boto3.client("connect", region_name="us-east-1")
        stubber = Stubber(client)

        expected_params = {
            "InstanceId": INSTANCE_ID,
            "ContactId": CONTACT_ID,
        }
        stubber.add_client_error(
            "describe_contact",
            service_error_code="ResourceNotFoundException",
            service_message="The contact was not found.",
            expected_params=expected_params,
        )
        stubber.activate()

        wrapper = ConnectWrapper(client)
        with pytest.raises(Exception) as exc_info:
            wrapper.describe_contact(INSTANCE_ID, CONTACT_ID)

        assert (
            exc_info.value.response["Error"]["Code"]
            == "ResourceNotFoundException"
        )

        stubber.deactivate()


# ---------------------------------------------------------------------------
# list_instances – success
# ---------------------------------------------------------------------------
class TestListInstancesSuccess:
    def test_returns_instances(self):
        client = boto3.client("connect", region_name="us-east-1")
        stubber = Stubber(client)

        stubber.add_response(
            "list_instances",
            _make_list_instances_response(),
            {},
        )
        stubber.activate()

        wrapper = ConnectWrapper(client)
        instances = wrapper.list_instances()

        assert len(instances) == 1
        assert instances[0]["Id"] == INSTANCE_ID
        assert instances[0]["InstanceStatus"] == "ACTIVE"

        stubber.deactivate()


# ---------------------------------------------------------------------------
# list_instances – error
# ---------------------------------------------------------------------------
class TestListInstancesError:
    def test_internal_service_error(self):
        client = boto3.client("connect", region_name="us-east-1")
        stubber = Stubber(client)

        stubber.add_client_error(
            "list_instances",
            service_error_code="InternalServiceException",
            service_message="Internal error.",
        )
        stubber.activate()

        wrapper = ConnectWrapper(client)
        with pytest.raises(Exception) as exc_info:
            wrapper.list_instances()

        assert (
            exc_info.value.response["Error"]["Code"]
            == "InternalServiceException"
        )

        stubber.deactivate()


# ---------------------------------------------------------------------------
# Static helper methods – extract_analytics_configuration
# ---------------------------------------------------------------------------
class TestExtractAnalyticsConfiguration:
    def test_extracts_config_when_present(self):
        contact = _make_describe_contact_response(include_contact_lens=True)[
            "Contact"
        ]
        config = ConnectWrapper.extract_analytics_configuration(contact)
        assert config is not None
        assert config["Enabled"] is True

    def test_returns_none_when_no_contact_lens(self):
        contact = _make_describe_contact_response(include_contact_lens=False)[
            "Contact"
        ]
        config = ConnectWrapper.extract_analytics_configuration(contact)
        assert config is None

    def test_returns_none_when_no_conversational_analytics(self):
        contact = {"ContactLens": {}}
        config = ConnectWrapper.extract_analytics_configuration(contact)
        assert config is None

    def test_returns_none_when_no_configuration(self):
        contact = {"ContactLens": {"ConversationalAnalytics": {}}}
        config = ConnectWrapper.extract_analytics_configuration(contact)
        assert config is None


# ---------------------------------------------------------------------------
# Static helper methods – inspect_* methods
# ---------------------------------------------------------------------------
class TestInspectHelpers:
    def _get_config(self):
        contact = _make_describe_contact_response(include_contact_lens=True)[
            "Contact"
        ]
        return ConnectWrapper.extract_analytics_configuration(contact)

    def test_inspect_language_configuration(self):
        config = self._get_config()
        lang = ConnectWrapper.inspect_language_configuration(config)
        assert lang["LanguageLocale"] == "en-US"
        assert lang["LanguageLocales"] == ["en-US"]

    def test_inspect_redaction_configuration(self):
        config = self._get_config()
        redaction = ConnectWrapper.inspect_redaction_configuration(config)
        assert redaction["Behavior"] == "Enable"
        assert redaction["Policy"] == "RedactedAndOriginal"
        assert "NAME" in redaction["Entities"]
        assert "CREDIT_DEBIT_NUMBER" in redaction["Entities"]
        assert redaction["MaskMode"] == "PII"

    def test_inspect_sentiment_configuration(self):
        config = self._get_config()
        sentiment = ConnectWrapper.inspect_sentiment_configuration(config)
        assert sentiment["Behavior"] == "Enable"

    def test_inspect_summary_configuration(self):
        config = self._get_config()
        summary = ConnectWrapper.inspect_summary_configuration(config)
        assert summary["SummaryModes"] == ["PostContact"]

    def test_inspect_channel_configuration(self):
        config = self._get_config()
        channel = ConnectWrapper.inspect_channel_configuration(config)
        assert channel["AnalyticsModes"] == ["PostCall"]

    def test_is_analytics_enabled_true(self):
        config = self._get_config()
        assert ConnectWrapper.is_analytics_enabled(config) is True

    def test_is_analytics_enabled_false(self):
        config = {"Enabled": False}
        assert ConnectWrapper.is_analytics_enabled(config) is False
