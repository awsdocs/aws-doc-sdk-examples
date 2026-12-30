# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

"""
Amazon SQS wrapper class for dead letter queue management and queue administration.

This module provides a wrapper class that encapsulates Amazon SQS operations
for tagging, permissions, visibility management, DLQ inspection, message
redrive, and queue purging.
"""

import json
import logging
from typing import Any, Dict, List, Optional

import boto3
from botocore.exceptions import ClientError

logger = logging.getLogger(__name__)


# snippet-start:[python.example_code.sqs.SqsWrapper.class]
# snippet-start:[python.example_code.sqs.SqsWrapper.decl]
class SqsWrapper:
    """Encapsulates Amazon SQS queue administration operations."""

    def __init__(self, sqs_client: boto3.client) -> None:
        """
        Initializes the SqsWrapper with an SQS client.

        :param sqs_client: A Boto3 Amazon SQS client.
        """
        self.sqs_client = sqs_client

    @classmethod
    def from_client(cls) -> "SqsWrapper":
        """
        Creates an SqsWrapper with a default SQS client.

        :return: An initialized SqsWrapper instance.
        """
        sqs_client = boto3.client("sqs")
        return cls(sqs_client)

    # snippet-end:[python.example_code.sqs.SqsWrapper.decl]

    def create_queue(
        self, queue_name: str, attributes: Optional[Dict[str, str]] = None
    ) -> str:
        """
        Creates an SQS queue.

        :param queue_name: The name for the queue.
        :param attributes: Optional dictionary of queue attributes.
        :return: The URL of the created queue.
        """
        try:
            params: Dict[str, Any] = dict()
            params["QueueName"] = queue_name
            if attributes is not None:
                params["Attributes"] = attributes
            response = self.sqs_client.create_queue(**params)
            queue_url = response["QueueUrl"]
            logger.info("Created queue '%s' with URL: %s", queue_name, queue_url)
            return queue_url
        except ClientError:
            logger.exception("Couldn't create queue '%s'.", queue_name)
            raise

    def get_queue_attributes(
        self, queue_url: str, attribute_names: List[str]
    ) -> Dict[str, str]:
        """
        Gets attributes of an SQS queue.

        :param queue_url: The URL of the queue.
        :param attribute_names: List of attribute names to retrieve.
        :return: Dictionary of attribute name-value pairs.
        """
        try:
            response = self.sqs_client.get_queue_attributes(
                QueueUrl=queue_url, AttributeNames=attribute_names
            )
            attributes = response.get("Attributes", dict())
            logger.info("Got attributes for queue %s.", queue_url)
            return attributes
        except ClientError:
            logger.exception("Couldn't get attributes for queue %s.", queue_url)
            raise

    def set_queue_attributes(
        self, queue_url: str, attributes: Dict[str, str]
    ) -> None:
        """
        Sets attributes on an SQS queue.

        :param queue_url: The URL of the queue.
        :param attributes: Dictionary of attribute name-value pairs to set.
        """
        try:
            self.sqs_client.set_queue_attributes(
                QueueUrl=queue_url, Attributes=attributes
            )
            logger.info("Set attributes on queue %s.", queue_url)
        except ClientError:
            logger.exception("Couldn't set attributes on queue %s.", queue_url)
            raise

    def send_message(
        self, queue_url: str, message_body: str
    ) -> Dict[str, str]:
        """
        Sends a message to an SQS queue.

        :param queue_url: The URL of the queue.
        :param message_body: The body of the message.
        :return: The response containing MessageId.
        """
        try:
            response = self.sqs_client.send_message(
                QueueUrl=queue_url, MessageBody=message_body
            )
            logger.info(
                "Sent message to queue %s. MessageId: %s",
                queue_url,
                response["MessageId"],
            )
            return response
        except ClientError:
            logger.exception("Couldn't send message to queue %s.", queue_url)
            raise

    def receive_messages(
        self,
        queue_url: str,
        max_number: int = 1,
        visibility_timeout: Optional[int] = None,
        wait_time: int = 0,
    ) -> List[Dict[str, Any]]:
        """
        Receives messages from an SQS queue.

        :param queue_url: The URL of the queue.
        :param max_number: Maximum number of messages to receive.
        :param visibility_timeout: Override for the message visibility timeout.
        :param wait_time: Wait time for long polling in seconds.
        :return: List of received messages.
        """
        try:
            params: Dict[str, Any] = dict()
            params["QueueUrl"] = queue_url
            params["MaxNumberOfMessages"] = max_number
            params["WaitTimeSeconds"] = wait_time
            if visibility_timeout is not None:
                params["VisibilityTimeout"] = visibility_timeout
            response = self.sqs_client.receive_message(**params)
            messages = response.get("Messages", list())
            logger.info(
                "Received %d message(s) from queue %s.", len(messages), queue_url
            )
            return messages
        except ClientError:
            logger.exception("Couldn't receive messages from queue %s.", queue_url)
            raise

    def delete_message(self, queue_url: str, receipt_handle: str) -> None:
        """
        Deletes a message from an SQS queue.

        :param queue_url: The URL of the queue.
        :param receipt_handle: The receipt handle of the message to delete.
        """
        try:
            self.sqs_client.delete_message(
                QueueUrl=queue_url, ReceiptHandle=receipt_handle
            )
            logger.info("Deleted message from queue %s.", queue_url)
        except ClientError:
            logger.exception("Couldn't delete message from queue %s.", queue_url)
            raise

    def delete_queue(self, queue_url: str) -> None:
        """
        Deletes an SQS queue.

        :param queue_url: The URL of the queue to delete.
        """
        try:
            self.sqs_client.delete_queue(QueueUrl=queue_url)
            logger.info("Deleted queue %s.", queue_url)
        except ClientError:
            logger.exception("Couldn't delete queue %s.", queue_url)
            raise

    # snippet-start:[python.example_code.sqs.TagQueue]
    def tag_queue(self, queue_url: str, tags: Dict[str, str]) -> None:
        """
        Adds cost allocation tags to an SQS queue.

        :param queue_url: The URL of the queue to tag.
        :param tags: Dictionary of tag key-value pairs to add.
        :raises ClientError: If the queue does not exist (QueueDoesNotExist).
        """
        try:
            self.sqs_client.tag_queue(QueueUrl=queue_url, Tags=tags)
            logger.info("Added %d tag(s) to queue %s.", len(tags), queue_url)
        except ClientError as error:
            if error.response["Error"]["Code"] == "QueueDoesNotExist":
                logger.error("Queue %s does not exist.", queue_url)
            raise

    # snippet-end:[python.example_code.sqs.TagQueue]

    # snippet-start:[python.example_code.sqs.ListQueueTags]
    def list_queue_tags(self, queue_url: str) -> Dict[str, str]:
        """
        Lists all cost allocation tags on an SQS queue.

        :param queue_url: The URL of the queue.
        :return: Dictionary of tag key-value pairs.
        :raises ClientError: If the queue does not exist (QueueDoesNotExist).
        """
        try:
            response = self.sqs_client.list_queue_tags(QueueUrl=queue_url)
            tags = response.get("Tags", dict())
            logger.info("Found %d tag(s) on queue %s.", len(tags), queue_url)
            return tags
        except ClientError as error:
            if error.response["Error"]["Code"] == "QueueDoesNotExist":
                logger.error("Queue %s does not exist.", queue_url)
            raise

    # snippet-end:[python.example_code.sqs.ListQueueTags]

    # snippet-start:[python.example_code.sqs.UntagQueue]
    def untag_queue(self, queue_url: str, tag_keys: List[str]) -> None:
        """
        Removes tags from an SQS queue.

        :param queue_url: The URL of the queue.
        :param tag_keys: List of tag keys to remove.
        :raises ClientError: If the queue does not exist (QueueDoesNotExist).
        """
        try:
            self.sqs_client.untag_queue(QueueUrl=queue_url, TagKeys=tag_keys)
            logger.info(
                "Removed tag(s) %s from queue %s.", tag_keys, queue_url
            )
        except ClientError as error:
            if error.response["Error"]["Code"] == "QueueDoesNotExist":
                logger.error("Queue %s does not exist.", queue_url)
            raise

    # snippet-end:[python.example_code.sqs.UntagQueue]

    # snippet-start:[python.example_code.sqs.AddPermission]
    def add_permission(
        self,
        queue_url: str,
        label: str,
        aws_account_ids: List[str],
        actions: List[str],
    ) -> None:
        """
        Grants another AWS account permission to perform actions on the queue.

        :param queue_url: The URL of the queue.
        :param label: A unique identifier for the permission statement.
        :param aws_account_ids: List of AWS account IDs to grant permission to.
        :param actions: List of SQS action names to allow.
        :raises ClientError: If the maximum number of permissions is reached (OverLimit).
        """
        try:
            self.sqs_client.add_permission(
                QueueUrl=queue_url,
                Label=label,
                AWSAccountIds=aws_account_ids,
                Actions=actions,
            )
            logger.info(
                "Added permission '%s' for account(s) %s on queue %s.",
                label,
                aws_account_ids,
                queue_url,
            )
        except ClientError as error:
            if error.response["Error"]["Code"] == "OverLimit":
                logger.error(
                    "Maximum number of permissions reached for queue %s.", queue_url
                )
            raise

    # snippet-end:[python.example_code.sqs.AddPermission]

    # snippet-start:[python.example_code.sqs.RemovePermission]
    def remove_permission(self, queue_url: str, label: str) -> None:
        """
        Revokes a previously granted permission from an SQS queue.

        :param queue_url: The URL of the queue.
        :param label: The unique identifier of the permission to remove.
        :raises ClientError: If the queue does not exist (QueueDoesNotExist).
        """
        try:
            self.sqs_client.remove_permission(QueueUrl=queue_url, Label=label)
            logger.info(
                "Removed permission '%s' from queue %s.", label, queue_url
            )
        except ClientError as error:
            if error.response["Error"]["Code"] == "QueueDoesNotExist":
                logger.error("Queue %s does not exist.", queue_url)
            raise

    # snippet-end:[python.example_code.sqs.RemovePermission]

    # snippet-start:[python.example_code.sqs.ChangeMessageVisibility]
    def change_message_visibility(
        self, queue_url: str, receipt_handle: str, visibility_timeout: int
    ) -> None:
        """
        Changes the visibility timeout of a received message.

        :param queue_url: The URL of the queue.
        :param receipt_handle: The receipt handle of the message.
        :param visibility_timeout: The new visibility timeout in seconds (0-43200).
        :raises ClientError: If the message is not in flight (MessageNotInflight).
        """
        try:
            self.sqs_client.change_message_visibility(
                QueueUrl=queue_url,
                ReceiptHandle=receipt_handle,
                VisibilityTimeout=visibility_timeout,
            )
            logger.info(
                "Changed visibility timeout to %d seconds for message in queue %s.",
                visibility_timeout,
                queue_url,
            )
        except ClientError as error:
            if error.response["Error"]["Code"] == "MessageNotInflight":
                logger.error(
                    "Message is not currently in flight in queue %s.", queue_url
                )
            raise

    # snippet-end:[python.example_code.sqs.ChangeMessageVisibility]

    # snippet-start:[python.example_code.sqs.PurgeQueue]
    def purge_queue(self, queue_url: str) -> None:
        """
        Deletes all messages from an SQS queue.

        :param queue_url: The URL of the queue to purge.
        :raises ClientError: If a purge is already in progress (PurgeQueueInProgress).
        """
        try:
            self.sqs_client.purge_queue(QueueUrl=queue_url)
            logger.info("Purge initiated for queue %s.", queue_url)
        except ClientError as error:
            if error.response["Error"]["Code"] == "PurgeQueueInProgress":
                logger.error(
                    "A purge is already in progress for queue %s.", queue_url
                )
            raise

    # snippet-end:[python.example_code.sqs.PurgeQueue]

    # snippet-start:[python.example_code.sqs.ListDeadLetterSourceQueues]
    def list_dead_letter_source_queues(self, queue_url: str) -> List[str]:
        """
        Lists queues that have the specified queue configured as their dead letter queue.
        Uses pagination to retrieve all results.

        :param queue_url: The URL of the dead letter queue.
        :return: List of source queue URLs.
        :raises ClientError: If the queue does not exist (QueueDoesNotExist).
        """
        try:
            source_queues = list()
            paginator = self.sqs_client.get_paginator(
                "list_dead_letter_source_queues"
            )
            for page in paginator.paginate(QueueUrl=queue_url):
                source_queues.extend(page.get("queueUrls", list()))
            logger.info(
                "Found %d source queue(s) for DLQ %s.",
                len(source_queues),
                queue_url,
            )
            return source_queues
        except ClientError as error:
            if error.response["Error"]["Code"] == "QueueDoesNotExist":
                logger.error("DLQ %s does not exist.", queue_url)
            raise

    # snippet-end:[python.example_code.sqs.ListDeadLetterSourceQueues]

    # snippet-start:[python.example_code.sqs.StartMessageMoveTask]
    def start_message_move_task(
        self,
        source_arn: str,
        destination_arn: Optional[str] = None,
        max_number_of_messages_per_second: Optional[int] = None,
    ) -> str:
        """
        Starts an asynchronous task to move messages from a DLQ back to a source
        or custom destination queue.

        :param source_arn: The ARN of the DLQ containing messages to move.
        :param destination_arn: The ARN of the destination queue. If omitted,
            messages return to their original source queues.
        :param max_number_of_messages_per_second: Maximum messages per second
            to move (up to 500).
        :return: The TaskHandle for the message move task.
        :raises ClientError: If the queue does not exist (ResourceNotFoundException).
        """
        try:
            params: Dict[str, Any] = dict()
            params["SourceArn"] = source_arn
            if destination_arn is not None:
                params["DestinationArn"] = destination_arn
            if max_number_of_messages_per_second is not None:
                params["MaxNumberOfMessagesPerSecond"] = (
                    max_number_of_messages_per_second
                )
            response = self.sqs_client.start_message_move_task(**params)
            task_handle = response["TaskHandle"]
            logger.info(
                "Started message move task from %s. TaskHandle: %s",
                source_arn,
                task_handle,
            )
            return task_handle
        except ClientError as error:
            if error.response["Error"]["Code"] == "ResourceNotFoundException":
                logger.error(
                    "Source queue %s does not exist.", source_arn
                )
            raise

    # snippet-end:[python.example_code.sqs.StartMessageMoveTask]

    # snippet-start:[python.example_code.sqs.ListMessageMoveTasks]
    def list_message_move_tasks(
        self, source_arn: str, max_results: int = 10
    ) -> List[Dict[str, Any]]:
        """
        Lists recent message movement tasks for a DLQ.

        :param source_arn: The ARN of the DLQ whose move tasks to list.
        :param max_results: Maximum number of results (up to 10).
        :return: List of message move task entries.
        :raises ClientError: If the queue does not exist (ResourceNotFoundException).
        """
        try:
            response = self.sqs_client.list_message_move_tasks(
                SourceArn=source_arn, MaxResults=max_results
            )
            results = response.get("Results", list())
            logger.info(
                "Found %d message move task(s) for %s.",
                len(results),
                source_arn,
            )
            return results
        except ClientError as error:
            if error.response["Error"]["Code"] == "ResourceNotFoundException":
                logger.error("Queue %s does not exist.", source_arn)
            raise

    # snippet-end:[python.example_code.sqs.ListMessageMoveTasks]


# snippet-end:[python.example_code.sqs.SqsWrapper.class]
