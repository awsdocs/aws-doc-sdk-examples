# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

"""
Amazon Connect wrapper class for the DescribeContact API with Contact Lens
conversational analytics configuration.

This module provides a wrapper for the Amazon Connect DescribeContact API,
demonstrating how to retrieve and inspect the Contact Lens conversational
analytics configuration from a contact's details.
"""

import logging
from typing import Optional

import boto3
from botocore.client import BaseClient
from botocore.exceptions import ClientError

logger = logging.getLogger(__name__)


# snippet-start:[python.example_code.connect.ConnectWrapper.decl]
class ConnectWrapper:
    """Encapsulates Amazon Connect operations."""

    def __init__(self, connect_client: BaseClient) -> None:
        """
        Initializes the ConnectWrapper with an Amazon Connect client.

        :param connect_client: A Boto3 Amazon Connect client.
        """
        self.client = connect_client

    @classmethod
    def from_client(cls) -> "ConnectWrapper":
        """
        Creates a ConnectWrapper using the default boto3 client.

        :return: A new ConnectWrapper instance.
        """
        connect_client = boto3.client("connect")
        return cls(connect_client)

    # snippet-end:[python.example_code.connect.ConnectWrapper.decl]

    # snippet-start:[python.example_code.connect.DescribeContact]
    def describe_contact(self, instance_id: str, contact_id: str) -> dict:
        """
        Retrieves details for the specified contact, including the Contact Lens
        conversational analytics configuration.

        :param instance_id: The identifier of the Amazon Connect instance.
        :param contact_id: The identifier of the contact.
        :return: A dictionary containing the contact details.
        :raises ClientError: If the API call fails (e.g., ResourceNotFoundException).
        """
        try:
            response = self.client.describe_contact(
                InstanceId=instance_id,
                ContactId=contact_id,
            )
            contact = response.get("Contact", {})
            logger.info(
                "Successfully described contact '%s' in instance '%s'.",
                contact_id,
                instance_id,
            )
            return contact
        except ClientError as err:
            if err.response["Error"]["Code"] == "ResourceNotFoundException":
                logger.error(
                    "Contact '%s' or instance '%s' not found. Verify that the "
                    "contact ID is valid, the contact has not expired (contacts "
                    "are retained for 24 months), and the instance ID is correct.",
                    contact_id,
                    instance_id,
                )
            else:
                logger.error(
                    "Failed to describe contact '%s': %s",
                    contact_id,
                    err.response["Error"]["Message"],
                )
            raise

    # snippet-end:[python.example_code.connect.DescribeContact]

    # snippet-start:[python.example_code.connect.ListInstances]
    def list_instances(self) -> list:
        """
        Lists Amazon Connect instances in the account.

        :return: A list of instance summary dictionaries.
        """
        try:
            instances = []
            paginator = self.client.get_paginator("list_instances")
            for page in paginator.paginate():
                instances.extend(page.get("InstanceSummaryList", []))
            logger.info("Found %d Connect instance(s).", len(instances))
            return instances
        except ClientError as err:
            logger.error(
                "Failed to list Connect instances: %s",
                err.response["Error"]["Message"],
            )
            raise

    # snippet-end:[python.example_code.connect.ListInstances]

    @staticmethod
    def extract_analytics_configuration(contact: dict) -> Optional[dict]:
        """
        Extracts the Contact Lens conversational analytics configuration from
        a contact's details.

        :param contact: The contact dictionary from describe_contact.
        :return: The analytics configuration dictionary, or None if not present.
        """
        contact_lens = contact.get("ContactLens", None)
        if contact_lens is None:
            logger.info("No Contact Lens data found for this contact.")
            return None

        conversational_analytics = contact_lens.get("ConversationalAnalytics", None)
        if conversational_analytics is None:
            logger.info("No conversational analytics data found for this contact.")
            return None

        configuration = conversational_analytics.get("Configuration", None)
        if configuration is None:
            logger.info("No analytics configuration found for this contact.")
            return None

        logger.info("Successfully extracted analytics configuration.")
        return configuration

    @staticmethod
    def inspect_language_configuration(config: dict) -> dict:
        """
        Inspects the language configuration from the analytics configuration.

        :param config: The analytics configuration dictionary.
        :return: A dictionary with language locale information.
        """
        result = {}
        result["LanguageLocale"] = config.get("LanguageLocale", None)
        result["LanguageLocales"] = config.get("LanguageLocales", [])
        return result

    @staticmethod
    def inspect_redaction_configuration(config: dict) -> dict:
        """
        Inspects the redaction configuration from the analytics configuration.

        :param config: The analytics configuration dictionary.
        :return: A dictionary with redaction settings.
        """
        redaction = config.get("RedactionConfiguration", {})
        result = {}
        result["Behavior"] = redaction.get("Behavior", None)
        result["Policy"] = redaction.get("Policy", None)
        result["Entities"] = redaction.get("Entities", [])
        result["MaskMode"] = redaction.get("MaskMode", None)
        return result

    @staticmethod
    def inspect_sentiment_configuration(config: dict) -> dict:
        """
        Inspects the sentiment configuration from the analytics configuration.

        :param config: The analytics configuration dictionary.
        :return: A dictionary with sentiment settings.
        """
        sentiment = config.get("SentimentConfiguration", {})
        result = {}
        result["Behavior"] = sentiment.get("Behavior", None)
        return result

    @staticmethod
    def inspect_summary_configuration(config: dict) -> dict:
        """
        Inspects the summary configuration from the analytics configuration.

        :param config: The analytics configuration dictionary.
        :return: A dictionary with summary settings.
        """
        summary = config.get("SummaryConfiguration", {})
        result = {}
        result["SummaryModes"] = summary.get("SummaryModes", [])
        return result

    @staticmethod
    def inspect_channel_configuration(config: dict) -> dict:
        """
        Inspects the channel configuration from the analytics configuration.

        :param config: The analytics configuration dictionary.
        :return: A dictionary with channel settings.
        """
        channel = config.get("ChannelConfiguration", {})
        result = {}
        result["AnalyticsModes"] = channel.get("AnalyticsModes", [])
        return result

    @staticmethod
    def is_analytics_enabled(config: dict) -> bool:
        """
        Checks if conversational analytics is enabled.

        :param config: The analytics configuration dictionary.
        :return: True if analytics is enabled, False otherwise.
        """
        return config.get("Enabled", False)
