# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

"""
Wrapper class for Amazon Connect operations used by the Basics scenario.

This module encapsulates Amazon Connect API calls, providing a clean interface
for provisioning and managing a cloud contact center.
"""

import json
import logging
import time
import uuid
from typing import Any, Dict, List, Optional

import boto3
from botocore.exceptions import ClientError

logger = logging.getLogger(__name__)


# snippet-start:[python.example_code.connect.ConnectWrapper.decl]
class ConnectWrapper:
    """Encapsulates Amazon Connect operations."""

    def __init__(self, connect_client: boto3.client) -> None:
        """
        Initializes the ConnectWrapper with an Amazon Connect client.

        :param connect_client: A Boto3 Amazon Connect client.
        """
        self.connect_client = connect_client

    @classmethod
    def from_client(cls) -> "ConnectWrapper":
        """Creates a ConnectWrapper with a default Boto3 Connect client."""
        connect_client = boto3.client("connect")
        return cls(connect_client)

    # snippet-end:[python.example_code.connect.ConnectWrapper.decl]

    # snippet-start:[python.example_code.connect.CreateInstance]
    def create_instance(
        self,
        instance_alias: str,
        identity_management_type: str = "CONNECT_MANAGED",
        inbound_calls_enabled: bool = True,
        outbound_calls_enabled: bool = True,
    ) -> Dict[str, str]:
        """
        Creates an Amazon Connect instance.

        :param instance_alias: A unique alias for the instance.
        :param identity_management_type: The type of identity management.
        :param inbound_calls_enabled: Whether inbound calls are enabled.
        :param outbound_calls_enabled: Whether outbound calls are enabled.
        :return: A dict containing the instance 'Id' and 'Arn'.
        :raises ClientError: If the request is invalid (InvalidRequestException).
        """
        try:
            response = self.connect_client.create_instance(
                IdentityManagementType=identity_management_type,
                InstanceAlias=instance_alias,
                InboundCallsEnabled=inbound_calls_enabled,
                OutboundCallsEnabled=outbound_calls_enabled,
            )
            instance_id = response["Id"]
            instance_arn = response["Arn"]
            logger.info("Created instance %s (ARN: %s).", instance_id, instance_arn)
            return {"Id": instance_id, "Arn": instance_arn}
        except ClientError as err:
            if err.response["Error"]["Code"] == "InvalidRequestException":
                logger.error(
                    "Invalid request when creating instance with alias '%s': %s",
                    instance_alias,
                    err.response["Error"]["Message"],
                )
            raise
    # snippet-end:[python.example_code.connect.CreateInstance]

    # snippet-start:[python.example_code.connect.DescribeInstance]
    def describe_instance(self, instance_id: str) -> Dict[str, Any]:
        """
        Describes an Amazon Connect instance.

        :param instance_id: The identifier of the instance.
        :return: A dict containing instance details.
        :raises ClientError: If the instance is not found (ResourceNotFoundException).
        """
        try:
            response = self.connect_client.describe_instance(InstanceId=instance_id)
            instance = response["Instance"]
            logger.info(
                "Described instance %s, status: %s.",
                instance_id,
                instance.get("InstanceStatus", "UNKNOWN"),
            )
            return instance
        except ClientError as err:
            if err.response["Error"]["Code"] == "ResourceNotFoundException":
                logger.error("Instance %s not found.", instance_id)
            raise
    # snippet-end:[python.example_code.connect.DescribeInstance]

    def wait_for_instance_active(
        self,
        instance_id: str,
        max_wait_seconds: int = 600,
        initial_delay: int = 10,
        max_delay: int = 30,
    ) -> Dict[str, Any]:
        """
        Polls DescribeInstance until the instance reaches ACTIVE status.

        :param instance_id: The identifier of the instance to poll.
        :param max_wait_seconds: Maximum total time to wait in seconds.
        :param initial_delay: Initial delay between polls in seconds.
        :param max_delay: Maximum delay between polls in seconds.
        :return: The instance details once active.
        :raises TimeoutError: If the instance does not become active in time.
        :raises RuntimeError: If instance creation fails.
        """
        elapsed = 0
        delay = initial_delay
        while elapsed < max_wait_seconds:
            instance = self.describe_instance(instance_id)
            status = instance.get("InstanceStatus", "UNKNOWN")
            if status == "ACTIVE":
                logger.info("Instance %s is now ACTIVE.", instance_id)
                return instance
            elif status == "CREATION_FAILED":
                reason = instance.get("StatusReason", dict()).get(
                    "Message", "Unknown reason"
                )
                raise RuntimeError(
                    f"Instance creation failed for {instance_id}: {reason}"
                )
            else:
                logger.info(
                    "Instance status: %s. Waiting %d seconds...", status, delay
                )
                time.sleep(delay)
                elapsed += delay
                delay = min(delay * 2, max_delay)
        raise TimeoutError(
            f"Instance {instance_id} did not become ACTIVE within {max_wait_seconds} seconds."
        )

    # snippet-start:[python.example_code.connect.CreateHoursOfOperation]
    def create_hours_of_operation(
        self,
        instance_id: str,
        name: str,
        description: str,
        time_zone: str,
        config: List[Dict[str, Any]],
    ) -> Dict[str, str]:
        """
        Creates hours of operation for an Amazon Connect instance.

        :param instance_id: The identifier of the instance.
        :param name: The name for the hours of operation.
        :param description: A description of the hours of operation.
        :param time_zone: The time zone (e.g., 'America/New_York').
        :param config: A list of HoursOfOperationConfig entries.
        :return: A dict containing 'HoursOfOperationId' and 'HoursOfOperationArn'.
        :raises ClientError: If a duplicate resource exists (DuplicateResourceException).
        """
        try:
            response = self.connect_client.create_hours_of_operation(
                InstanceId=instance_id,
                Name=name,
                Description=description,
                TimeZone=time_zone,
                Config=config,
            )
            hours_id = response["HoursOfOperationId"]
            hours_arn = response["HoursOfOperationArn"]
            logger.info("Created hours of operation %s (ARN: %s).", hours_id, hours_arn)
            return {
                "HoursOfOperationId": hours_id,
                "HoursOfOperationArn": hours_arn,
            }
        except ClientError as err:
            if err.response["Error"]["Code"] == "DuplicateResourceException":
                logger.error(
                    "Duplicate resource when creating hours of operation '%s': %s",
                    name,
                    err.response["Error"]["Message"],
                )
            raise
    # snippet-end:[python.example_code.connect.CreateHoursOfOperation]

    # snippet-start:[python.example_code.connect.CreateQueue]
    def create_queue(
        self,
        instance_id: str,
        name: str,
        description: str,
        hours_of_operation_id: str,
    ) -> Dict[str, str]:
        """
        Creates a queue in an Amazon Connect instance.

        :param instance_id: The identifier of the instance.
        :param name: The name of the queue.
        :param description: A description of the queue.
        :param hours_of_operation_id: The ID of the hours of operation to associate.
        :return: A dict containing 'QueueId' and 'QueueArn'.
        :raises ClientError: If parameters are invalid (InvalidParameterException).
        """
        try:
            response = self.connect_client.create_queue(
                InstanceId=instance_id,
                Name=name,
                Description=description,
                HoursOfOperationId=hours_of_operation_id,
            )
            queue_id = response["QueueId"]
            queue_arn = response["QueueArn"]
            logger.info("Created queue %s (ARN: %s).", queue_id, queue_arn)
            return {"QueueId": queue_id, "QueueArn": queue_arn}
        except ClientError as err:
            if err.response["Error"]["Code"] == "InvalidParameterException":
                logger.error(
                    "Invalid parameter when creating queue '%s': %s",
                    name,
                    err.response["Error"]["Message"],
                )
            raise
    # snippet-end:[python.example_code.connect.CreateQueue]

    # snippet-start:[python.example_code.connect.CreateContactFlow]
    def create_contact_flow(
        self,
        instance_id: str,
        name: str,
        description: str,
        flow_type: str,
        content: str,
        status: str = "PUBLISHED",
    ) -> Dict[str, str]:
        """
        Creates a contact flow in an Amazon Connect instance.

        :param instance_id: The identifier of the instance.
        :param name: The name of the contact flow.
        :param description: A description of the contact flow.
        :param flow_type: The type of the flow (e.g., 'CONTACT_FLOW').
        :param content: JSON string defining the flow using Connect Flow Language.
        :param status: The status of the flow ('PUBLISHED' or 'SAVED').
        :return: A dict containing 'ContactFlowId' and 'ContactFlowArn'.
        :raises ClientError: If the contact flow is invalid (InvalidContactFlowException).
        """
        try:
            response = self.connect_client.create_contact_flow(
                InstanceId=instance_id,
                Name=name,
                Description=description,
                Type=flow_type,
                Content=content,
                Status=status,
            )
            flow_id = response["ContactFlowId"]
            flow_arn = response["ContactFlowArn"]
            logger.info("Created contact flow %s (ARN: %s).", flow_id, flow_arn)
            return {"ContactFlowId": flow_id, "ContactFlowArn": flow_arn}
        except ClientError as err:
            if err.response["Error"]["Code"] == "InvalidContactFlowException":
                logger.error(
                    "Invalid contact flow '%s': %s",
                    name,
                    err.response["Error"].get("Message", "Flow validation failed"),
                )
            raise
    # snippet-end:[python.example_code.connect.CreateContactFlow]

    # snippet-start:[python.example_code.connect.CreateRoutingProfile]
    def create_routing_profile(
        self,
        instance_id: str,
        name: str,
        description: str,
        default_outbound_queue_id: str,
        media_concurrencies: List[Dict[str, Any]],
        queue_configs: List[Dict[str, Any]],
    ) -> Dict[str, str]:
        """
        Creates a routing profile in an Amazon Connect instance.

        :param instance_id: The identifier of the instance.
        :param name: The name of the routing profile.
        :param description: A description of the routing profile.
        :param default_outbound_queue_id: The default outbound queue ID.
        :param media_concurrencies: A list of media concurrency configurations.
        :param queue_configs: A list of queue configuration entries.
        :return: A dict containing 'RoutingProfileId' and 'RoutingProfileArn'.
        :raises ClientError: If a duplicate resource exists (DuplicateResourceException).
        """
        try:
            response = self.connect_client.create_routing_profile(
                InstanceId=instance_id,
                Name=name,
                Description=description,
                DefaultOutboundQueueId=default_outbound_queue_id,
                MediaConcurrencies=media_concurrencies,
                QueueConfigs=queue_configs,
            )
            profile_id = response["RoutingProfileId"]
            profile_arn = response["RoutingProfileArn"]
            logger.info(
                "Created routing profile %s (ARN: %s).", profile_id, profile_arn
            )
            return {"RoutingProfileId": profile_id, "RoutingProfileArn": profile_arn}
        except ClientError as err:
            if err.response["Error"]["Code"] == "DuplicateResourceException":
                logger.error(
                    "Duplicate resource when creating routing profile '%s': %s",
                    name,
                    err.response["Error"]["Message"],
                )
            raise
    # snippet-end:[python.example_code.connect.CreateRoutingProfile]

    # snippet-start:[python.example_code.connect.ListSecurityProfiles]
    def list_security_profiles(self, instance_id: str) -> List[Dict[str, str]]:
        """
        Lists security profiles for an Amazon Connect instance using pagination.

        :param instance_id: The identifier of the instance.
        :return: A list of security profile summary dicts with 'Id', 'Arn', 'Name'.
        :raises ClientError: If the instance is not found (ResourceNotFoundException).
        """
        try:
            profiles = list()
            paginator = self.connect_client.get_paginator("list_security_profiles")
            for page in paginator.paginate(InstanceId=instance_id):
                profiles.extend(page.get("SecurityProfileSummaryList", list()))
            logger.info(
                "Found %d security profiles for instance %s.",
                len(profiles),
                instance_id,
            )
            return profiles
        except ClientError as err:
            if err.response["Error"]["Code"] == "ResourceNotFoundException":
                logger.error(
                    "Instance %s not found when listing security profiles.",
                    instance_id,
                )
            raise
    # snippet-end:[python.example_code.connect.ListSecurityProfiles]

    # snippet-start:[python.example_code.connect.CreateUser]
    def create_user(
        self,
        instance_id: str,
        username: str,
        password: str,
        identity_info: Dict[str, str],
        phone_config: Dict[str, Any],
        security_profile_ids: List[str],
        routing_profile_id: str,
    ) -> Dict[str, str]:
        """
        Creates an agent user in an Amazon Connect instance.

        :param instance_id: The identifier of the instance.
        :param username: The username for the agent.
        :param password: The password for the agent.
        :param identity_info: A dict with 'FirstName' and 'LastName'.
        :param phone_config: A dict with phone configuration settings.
        :param security_profile_ids: A list of security profile IDs.
        :param routing_profile_id: The routing profile ID for the agent.
        :return: A dict containing 'UserId' and 'UserArn'.
        :raises ClientError: If the limit is exceeded (LimitExceededException).
        """
        try:
            response = self.connect_client.create_user(
                InstanceId=instance_id,
                Username=username,
                Password=password,
                IdentityInfo=identity_info,
                PhoneConfig=phone_config,
                SecurityProfileIds=security_profile_ids,
                RoutingProfileId=routing_profile_id,
            )
            user_id = response["UserId"]
            user_arn = response["UserArn"]
            logger.info("Created user %s (ARN: %s).", user_id, user_arn)
            return {"UserId": user_id, "UserArn": user_arn}
        except ClientError as err:
            if err.response["Error"]["Code"] == "LimitExceededException":
                logger.error(
                    "Limit exceeded when creating user '%s': %s",
                    username,
                    err.response["Error"]["Message"],
                )
            raise
    # snippet-end:[python.example_code.connect.CreateUser]

    # snippet-start:[python.example_code.connect.DeleteUser]
    def delete_user(self, instance_id: str, user_id: str) -> None:
        """
        Deletes an agent user from an Amazon Connect instance.

        :param instance_id: The identifier of the instance.
        :param user_id: The identifier of the user to delete.
        :raises ClientError: If the user is not found (ResourceNotFoundException).
        """
        try:
            self.connect_client.delete_user(
                InstanceId=instance_id,
                UserId=user_id,
            )
            logger.info("Deleted user %s from instance %s.", user_id, instance_id)
        except ClientError as err:
            if err.response["Error"]["Code"] == "ResourceNotFoundException":
                logger.warning(
                    "User %s not found (may already be deleted).", user_id
                )
            raise
    # snippet-end:[python.example_code.connect.DeleteUser]

    # snippet-start:[python.example_code.connect.DeleteInstance]
    def delete_instance(self, instance_id: str) -> None:
        """
        Deletes an Amazon Connect instance and all associated resources.

        :param instance_id: The identifier of the instance to delete.
        :raises ClientError: If the instance is not found (ResourceNotFoundException).
        """
        try:
            self.connect_client.delete_instance(InstanceId=instance_id)
            logger.info("Deleted instance %s.", instance_id)
        except ClientError as err:
            if err.response["Error"]["Code"] == "ResourceNotFoundException":
                logger.warning(
                    "Instance %s not found (may already be deleted).", instance_id
                )
            raise
    # snippet-end:[python.example_code.connect.DeleteInstance]


# snippet-end:[python.example_code.connect.ConnectWrapper.decl]
