# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

"""
Wrapper class for Amazon Connect operations demonstrating the Cases on Contact feature.
"""

import logging
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

import boto3
from botocore.exceptions import ClientError

logger = logging.getLogger(__name__)


# snippet-start:[python.example_code.connect.ConnectWrapper.decl]
class ConnectWrapper:
    """Encapsulates Amazon Connect operations for the Cases on Contact feature."""

    def __init__(self, connect_client: boto3.client) -> None:
        """
        Initializes the ConnectWrapper with an Amazon Connect client.

        :param connect_client: A Boto3 Amazon Connect client.
        """
        self.connect_client = connect_client

    @classmethod
    def from_client(cls) -> "ConnectWrapper":
        """
        Creates a ConnectWrapper using a default Boto3 Amazon Connect client.

        :return: A ConnectWrapper instance.
        """
        connect_client = boto3.client("connect")
        return cls(connect_client)

    # snippet-end:[python.example_code.connect.ConnectWrapper.decl]

    # snippet-start:[python.example_code.connect.ListInstances]
    def list_instances(self) -> List[Dict[str, Any]]:
        """
        Lists all Amazon Connect instances in the account using pagination.

        :return: A list of instance summary dictionaries.
        :raises ClientError: If the request fails (InvalidRequestException,
            InternalServiceException).
        """
        try:
            instances = list()
            paginator = self.connect_client.get_paginator("list_instances")
            for page in paginator.paginate():
                instances.extend(page.get("InstanceSummaryList", list()))
            logger.info("Found %d Amazon Connect instance(s).", len(instances))
            return instances
        except ClientError as err:
            if err.response["Error"]["Code"] == "InvalidRequestException":
                logger.error(
                    "Invalid request when listing instances: %s",
                    err.response["Error"]["Message"],
                )
            elif err.response["Error"]["Code"] == "InternalServiceException":
                logger.error(
                    "Internal service error when listing instances: %s",
                    err.response["Error"]["Message"],
                )
            raise

    # snippet-end:[python.example_code.connect.ListInstances]

    # snippet-start:[python.example_code.connect.DescribeContact]
    def describe_contact(
        self, instance_id: str, contact_id: str
    ) -> Dict[str, Any]:
        """
        Retrieves detailed information about a specific contact, including the
        Cases field that contains associated case IDs and reference numbers.

        :param instance_id: The identifier of the Amazon Connect instance.
        :param contact_id: The identifier of the contact to describe.
        :return: The Contact object dictionary.
        :raises ClientError: If the request fails (ResourceNotFoundException,
            InvalidParameterException, InvalidRequestException,
            InternalServiceException, ThrottlingException).
        """
        try:
            response = self.connect_client.describe_contact(
                InstanceId=instance_id,
                ContactId=contact_id,
            )
            contact = response.get("Contact", dict())
            logger.info("Described contact %s successfully.", contact_id)
            return contact
        except ClientError as err:
            error_code = err.response["Error"]["Code"]
            if error_code == "ResourceNotFoundException":
                logger.error(
                    "Contact or instance not found: %s",
                    err.response["Error"]["Message"],
                )
            elif error_code == "InvalidParameterException":
                logger.error(
                    "Invalid parameter: %s",
                    err.response["Error"]["Message"],
                )
            elif error_code == "InvalidRequestException":
                logger.error(
                    "Invalid request: %s",
                    err.response["Error"]["Message"],
                )
            elif error_code == "InternalServiceException":
                logger.error(
                    "Internal service error: %s",
                    err.response["Error"]["Message"],
                )
            elif error_code == "ThrottlingException":
                logger.error(
                    "Request was throttled: %s",
                    err.response["Error"]["Message"],
                )
            raise

    # snippet-end:[python.example_code.connect.DescribeContact]

    # snippet-start:[python.example_code.connect.SearchContacts]
    def search_contacts(
        self,
        instance_id: str,
        start_time: datetime,
        end_time: datetime,
        time_range_type: str = "INITIATION_TIMESTAMP",
        max_results: int = 100,
    ) -> List[Dict[str, Any]]:
        """
        Searches for contacts in an Amazon Connect instance within a time range
        using pagination.

        :param instance_id: The identifier of the Amazon Connect instance.
        :param start_time: The start of the time range.
        :param end_time: The end of the time range.
        :param time_range_type: The type of timestamp to search on.
            Valid values: INITIATION_TIMESTAMP, SCHEDULED_TIMESTAMP,
            CONNECTED_TO_AGENT_TIMESTAMP, DISCONNECT_TIMESTAMP.
        :param max_results: Maximum number of results per page (1-100).
        :return: A list of ContactSearchSummary dictionaries.
        :raises ClientError: If the request fails (InvalidParameterException,
            InvalidRequestException, ResourceNotFoundException,
            InternalServiceException, ThrottlingException).
        """
        try:
            contacts = list()
            paginator = self.connect_client.get_paginator("search_contacts")
            page_iterator = paginator.paginate(
                InstanceId=instance_id,
                TimeRange={
                    "Type": time_range_type,
                    "StartTime": start_time,
                    "EndTime": end_time,
                },
                PaginationConfig={
                    "PageSize": max_results,
                },
            )
            for page in page_iterator:
                contacts.extend(page.get("Contacts", list()))
            logger.info("Found %d contact(s) in the time range.", len(contacts))
            return contacts
        except ClientError as err:
            error_code = err.response["Error"]["Code"]
            if error_code == "InvalidParameterException":
                logger.error(
                    "Invalid parameter when searching contacts: %s",
                    err.response["Error"]["Message"],
                )
            elif error_code == "InvalidRequestException":
                logger.error(
                    "Invalid request when searching contacts: %s",
                    err.response["Error"]["Message"],
                )
            elif error_code == "ResourceNotFoundException":
                logger.error(
                    "Instance not found: %s",
                    err.response["Error"]["Message"],
                )
            elif error_code == "InternalServiceException":
                logger.error(
                    "Internal service error: %s",
                    err.response["Error"]["Message"],
                )
            elif error_code == "ThrottlingException":
                logger.error(
                    "Request was throttled: %s",
                    err.response["Error"]["Message"],
                )
            raise

    # snippet-end:[python.example_code.connect.SearchContacts]
