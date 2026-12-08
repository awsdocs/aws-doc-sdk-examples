# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

"""
Purpose: Wrapper class for Amazon CloudWatch Logs operations demonstrating
account-level retention policies and the Essentials log class.
"""

import json
import logging
import time
from typing import Any, Optional

import boto3
from botocore.exceptions import ClientError

logger = logging.getLogger(__name__)


# snippet-start:[python.example_code.cloudwatch-logs.CloudWatchLogsWrapper.decl]
class CloudWatchLogsWrapper:
    """Encapsulates Amazon CloudWatch Logs operations."""

    def __init__(self, client: boto3.client) -> None:
        """
        Initializes the CloudWatchLogsWrapper with a CloudWatch Logs client.

        :param client: A Boto3 CloudWatch Logs client.
        """
        self.client = client

    @classmethod
    def from_client(cls) -> "CloudWatchLogsWrapper":
        """
        Creates a CloudWatchLogsWrapper with a default CloudWatch Logs client.

        :return: An instance of CloudWatchLogsWrapper.
        """
        client = boto3.client("logs")
        return cls(client)
    # snippet-end:[python.example_code.cloudwatch-logs.CloudWatchLogsWrapper.decl]

    # snippet-start:[python.example_code.cloudwatch-logs.CreateLogGroup]
    def create_log_group(
        self,
        log_group_name: str,
        log_group_class: Optional[str] = None,
    ) -> None:
        """
        Creates a CloudWatch Logs log group.

        :param log_group_name: The name of the log group.
        :param log_group_class: The class of the log group (STANDARD or INFREQUENT_ACCESS).
        :raises ClientError: If the API call fails.
        """
        try:
            params = dict()
            params["logGroupName"] = log_group_name
            if log_group_class is not None:
                params["logGroupClass"] = log_group_class
            self.client.create_log_group(**params)
            logger.info("Created log group '%s'.", log_group_name)
        except ClientError as error:
            if error.response["Error"]["Code"] == "ResourceAlreadyExistsException":
                logger.warning(
                    "Log group '%s' already exists. Continuing.", log_group_name
                )
            else:
                logger.error(
                    "Failed to create log group '%s': %s", log_group_name, error
                )
                raise
    # snippet-end:[python.example_code.cloudwatch-logs.CreateLogGroup]

    # snippet-start:[python.example_code.cloudwatch-logs.CreateLogStream]
    def create_log_stream(
        self,
        log_group_name: str,
        log_stream_name: str,
    ) -> None:
        """
        Creates a log stream within a log group.

        :param log_group_name: The name of the log group.
        :param log_stream_name: The name of the log stream.
        :raises ClientError: If the API call fails.
        """
        try:
            self.client.create_log_stream(
                logGroupName=log_group_name,
                logStreamName=log_stream_name,
            )
            logger.info(
                "Created log stream '%s' in log group '%s'.",
                log_stream_name,
                log_group_name,
            )
        except ClientError as error:
            if error.response["Error"]["Code"] == "ResourceAlreadyExistsException":
                logger.warning(
                    "Log stream '%s' already exists. Continuing.", log_stream_name
                )
            else:
                logger.error(
                    "Failed to create log stream '%s': %s", log_stream_name, error
                )
                raise
    # snippet-end:[python.example_code.cloudwatch-logs.CreateLogStream]

    # snippet-start:[python.example_code.cloudwatch-logs.PutLogEvents]
    def put_log_events(
        self,
        log_group_name: str,
        log_stream_name: str,
        messages: list[str],
    ) -> dict[str, Any]:
        """
        Uploads a batch of log events to a specified log stream.

        :param log_group_name: The name of the log group.
        :param log_stream_name: The name of the log stream.
        :param messages: A list of log event messages.
        :return: The response from PutLogEvents.
        :raises ClientError: If the API call fails.
        """
        try:
            timestamp = int(time.time() * 1000)
            log_events = list()
            for i, message in enumerate(messages):
                log_events.append(
                    {"timestamp": timestamp + i, "message": message}
                )
            response = self.client.put_log_events(
                logGroupName=log_group_name,
                logStreamName=log_stream_name,
                logEvents=log_events,
            )
            logger.info(
                "Put %d log events into '%s/%s'.",
                len(messages),
                log_group_name,
                log_stream_name,
            )
            return response
        except ClientError as error:
            if error.response["Error"]["Code"] == "InvalidParameterException":
                logger.error(
                    "Invalid parameters for PutLogEvents: %s", error
                )
            else:
                logger.error("Failed to put log events: %s", error)
            raise
    # snippet-end:[python.example_code.cloudwatch-logs.PutLogEvents]

    # snippet-start:[python.example_code.cloudwatch-logs.PutRetentionPolicy]
    def put_retention_policy(
        self,
        log_group_name: str,
        retention_in_days: int,
    ) -> None:
        """
        Sets the retention period for a specific log group.

        :param log_group_name: The name of the log group.
        :param retention_in_days: Number of days to retain log events.
        :raises ClientError: If the API call fails.
        """
        try:
            self.client.put_retention_policy(
                logGroupName=log_group_name,
                retentionInDays=retention_in_days,
            )
            logger.info(
                "Set retention policy on '%s' to %d days.",
                log_group_name,
                retention_in_days,
            )
        except ClientError as error:
            if error.response["Error"]["Code"] == "ResourceNotFoundException":
                logger.error(
                    "Log group '%s' not found. Cannot set retention policy.",
                    log_group_name,
                )
            else:
                logger.error(
                    "Failed to set retention policy on '%s': %s",
                    log_group_name,
                    error,
                )
            raise
    # snippet-end:[python.example_code.cloudwatch-logs.PutRetentionPolicy]

    # snippet-start:[python.example_code.cloudwatch-logs.DescribeLogGroups]
    def describe_log_groups(
        self,
        log_group_name_prefix: Optional[str] = None,
        limit: Optional[int] = None,
    ) -> list[dict[str, Any]]:
        """
        Returns information about log groups.

        :param log_group_name_prefix: Filter by prefix.
        :param limit: Maximum items returned per page (1-50).
        :return: A list of log group description dictionaries.
        :raises ClientError: If the API call fails.
        """
        try:
            params = dict()
            if log_group_name_prefix is not None:
                params["logGroupNamePrefix"] = log_group_name_prefix
            if limit is not None:
                params["limit"] = limit
            log_groups = list()
            paginator = self.client.get_paginator("describe_log_groups")
            for page in paginator.paginate(**params):
                log_groups.extend(page.get("logGroups", list()))
            logger.info("Described %d log groups.", len(log_groups))
            return log_groups
        except ClientError as error:
            if error.response["Error"]["Code"] == "InvalidParameterException":
                logger.error(
                    "Invalid parameters for DescribeLogGroups: %s", error
                )
            else:
                logger.error("Failed to describe log groups: %s", error)
            raise
    # snippet-end:[python.example_code.cloudwatch-logs.DescribeLogGroups]

    # snippet-start:[python.example_code.cloudwatch-logs.PutAccountPolicy]
    def put_account_policy(
        self,
        policy_name: str,
        policy_document: str,
        policy_type: str,
        selection_criteria: Optional[str] = None,
        dry_run: bool = False,
    ) -> dict[str, Any]:
        """
        Creates or updates an account-level policy.

        :param policy_name: The name of the policy.
        :param policy_document: Policy configuration as a JSON string.
        :param policy_type: The type of policy (e.g., RETENTION_POLICY).
        :param selection_criteria: Limits the policy to a subset of log groups.
        :param dry_run: When True, previews impact without creating the policy.
        :return: The response from PutAccountPolicy.
        :raises ClientError: If the API call fails.
        """
        try:
            params = dict()
            params["policyName"] = policy_name
            params["policyDocument"] = policy_document
            params["policyType"] = policy_type
            if selection_criteria is not None:
                params["selectionCriteria"] = selection_criteria
            params["dryRun"] = dry_run
            response = self.client.put_account_policy(**params)
            if dry_run:
                logger.info(
                    "Dry run completed for account policy '%s'.", policy_name
                )
            else:
                logger.info("Created account policy '%s'.", policy_name)
            return response
        except ClientError as error:
            if error.response["Error"]["Code"] == "InvalidParameterException":
                logger.error(
                    "Invalid parameters for PutAccountPolicy: %s", error
                )
            else:
                logger.error(
                    "Failed to put account policy '%s': %s", policy_name, error
                )
            raise
    # snippet-end:[python.example_code.cloudwatch-logs.PutAccountPolicy]

    # snippet-start:[python.example_code.cloudwatch-logs.DescribeAccountPolicies]
    def describe_account_policies(
        self,
        policy_type: str,
        policy_name: Optional[str] = None,
    ) -> list[dict[str, Any]]:
        """
        Returns a list of account policies filtered by policy type.

        :param policy_type: The type of policy to retrieve.
        :param policy_name: Optional filter to only the policy with this name.
        :return: A list of account policy dictionaries.
        :raises ClientError: If the API call fails.
        """
        try:
            params = dict()
            params["policyType"] = policy_type
            if policy_name is not None:
                params["policyName"] = policy_name
            response = self.client.describe_account_policies(**params)
            policies = response.get("accountPolicies", list())
            logger.info(
                "Described %d account policies of type '%s'.",
                len(policies),
                policy_type,
            )
            return policies
        except ClientError as error:
            if error.response["Error"]["Code"] == "ResourceNotFoundException":
                logger.error(
                    "Account policy '%s' not found.", policy_name or policy_type
                )
            else:
                logger.error(
                    "Failed to describe account policies: %s", error
                )
            raise
    # snippet-end:[python.example_code.cloudwatch-logs.DescribeAccountPolicies]

    # snippet-start:[python.example_code.cloudwatch-logs.DeleteAccountPolicy]
    def delete_account_policy(
        self,
        policy_name: str,
        policy_type: str,
        dry_run: bool = False,
    ) -> dict[str, Any]:
        """
        Deletes an account-level policy or previews the impact of deletion.

        :param policy_name: The name of the policy to delete.
        :param policy_type: The type of policy to delete.
        :param dry_run: When True, previews impact without deleting.
        :return: The response from DeleteAccountPolicy.
        :raises ClientError: If the API call fails.
        """
        try:
            params = dict()
            params["policyName"] = policy_name
            params["policyType"] = policy_type
            params["dryRun"] = dry_run
            response = self.client.delete_account_policy(**params)
            if dry_run:
                logger.info(
                    "Dry run completed for deleting account policy '%s'.",
                    policy_name,
                )
            else:
                logger.info("Deleted account policy '%s'.", policy_name)
            return response
        except ClientError as error:
            if error.response["Error"]["Code"] == "ResourceNotFoundException":
                logger.error(
                    "Account policy '%s' not found. It may have already been deleted.",
                    policy_name,
                )
            else:
                logger.error(
                    "Failed to delete account policy '%s': %s",
                    policy_name,
                    error,
                )
            raise
    # snippet-end:[python.example_code.cloudwatch-logs.DeleteAccountPolicy]

    # snippet-start:[python.example_code.cloudwatch-logs.DeleteLogGroup]
    def delete_log_group(self, log_group_name: str) -> None:
        """
        Deletes a log group and permanently deletes all archived log events.

        :param log_group_name: The name of the log group to delete.
        :raises ClientError: If the API call fails.
        """
        try:
            self.client.delete_log_group(logGroupName=log_group_name)
            logger.info("Deleted log group '%s'.", log_group_name)
        except ClientError as error:
            if error.response["Error"]["Code"] == "ResourceNotFoundException":
                logger.info(
                    "Log group '%s' not found. It may have already been deleted.",
                    log_group_name,
                )
            else:
                logger.error(
                    "Failed to delete log group '%s': %s", log_group_name, error
                )
                raise
    # snippet-end:[python.example_code.cloudwatch-logs.DeleteLogGroup]
