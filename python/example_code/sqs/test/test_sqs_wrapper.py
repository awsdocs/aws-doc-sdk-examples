# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

"""
Unit tests for SqsWrapper methods using botocore Stubber.
Tests each wrapper method for success and error cases.
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import boto3
import pytest
from botocore.stub import Stubber
from botocore.exceptions import ClientError

from sqs_wrapper import SqsWrapper

# ---------------------------------------------------------------------------
# Fixture constants
# ---------------------------------------------------------------------------
QUEUE_URL = "https://sqs.us-east-1.amazonaws.com/123456789012/test-queue"
DLQ_URL = "https://sqs.us-east-1.amazonaws.com/123456789012/test-dlq"
QUEUE_ARN = "arn:aws:sqs:us-east-1:123456789012:test-queue"
DLQ_ARN = "arn:aws:sqs:us-east-1:123456789012:test-dlq"
RECEIPT_HANDLE = "AQEBwJnKyrHigUMZj6rYigCgxlaS3SLy0a" + "a" * 100
TASK_HANDLE = "eyJ0YXNrSWQiOiJkYzE2OWUwNC0wZTU1LTQ0ZDItYWE5" + "b" * 50
ACCOUNT_ID = "123456789012"


@pytest.fixture
def sqs_wrapper():
    """Creates an SqsWrapper with a stubbed client."""
    client = boto3.client("sqs", region_name="us-east-1")
    return SqsWrapper(client)


# ===========================================================================
# TagQueue
# ===========================================================================
class TestTagQueue:
    def test_tag_queue_success(self, sqs_wrapper):
        with Stubber(sqs_wrapper.sqs_client) as stubber:
            stubber.add_response(
                "tag_queue",
                {},
                expected_params={
                    "QueueUrl": QUEUE_URL,
                    "Tags": {"Environment": "Development"},
                },
            )
            sqs_wrapper.tag_queue(QUEUE_URL, {"Environment": "Development"})

    def test_tag_queue_error(self, sqs_wrapper):
        with Stubber(sqs_wrapper.sqs_client) as stubber:
            stubber.add_client_error(
                "tag_queue",
                service_error_code="QueueDoesNotExist",
                service_message="The specified queue does not exist.",
                expected_params={
                    "QueueUrl": QUEUE_URL,
                    "Tags": {"Environment": "Development"},
                },
            )
            with pytest.raises(ClientError) as exc_info:
                sqs_wrapper.tag_queue(QUEUE_URL, {"Environment": "Development"})
            assert exc_info.value.response["Error"]["Code"] == "QueueDoesNotExist"


# ===========================================================================
# ListQueueTags
# ===========================================================================
class TestListQueueTags:
    def test_list_queue_tags_success(self, sqs_wrapper):
        with Stubber(sqs_wrapper.sqs_client) as stubber:
            stubber.add_response(
                "list_queue_tags",
                {"Tags": {"Environment": "Development", "Team": "Cloud"}},
                expected_params={"QueueUrl": QUEUE_URL},
            )
            tags = sqs_wrapper.list_queue_tags(QUEUE_URL)
            assert tags == {"Environment": "Development", "Team": "Cloud"}

    def test_list_queue_tags_error(self, sqs_wrapper):
        with Stubber(sqs_wrapper.sqs_client) as stubber:
            stubber.add_client_error(
                "list_queue_tags",
                service_error_code="QueueDoesNotExist",
                service_message="The specified queue does not exist.",
                expected_params={"QueueUrl": QUEUE_URL},
            )
            with pytest.raises(ClientError) as exc_info:
                sqs_wrapper.list_queue_tags(QUEUE_URL)
            assert exc_info.value.response["Error"]["Code"] == "QueueDoesNotExist"


# ===========================================================================
# UntagQueue
# ===========================================================================
class TestUntagQueue:
    def test_untag_queue_success(self, sqs_wrapper):
        with Stubber(sqs_wrapper.sqs_client) as stubber:
            stubber.add_response(
                "untag_queue",
                {},
                expected_params={"QueueUrl": QUEUE_URL, "TagKeys": ["Team"]},
            )
            sqs_wrapper.untag_queue(QUEUE_URL, ["Team"])

    def test_untag_queue_error(self, sqs_wrapper):
        with Stubber(sqs_wrapper.sqs_client) as stubber:
            stubber.add_client_error(
                "untag_queue",
                service_error_code="QueueDoesNotExist",
                service_message="The specified queue does not exist.",
                expected_params={"QueueUrl": QUEUE_URL, "TagKeys": ["Team"]},
            )
            with pytest.raises(ClientError) as exc_info:
                sqs_wrapper.untag_queue(QUEUE_URL, ["Team"])
            assert exc_info.value.response["Error"]["Code"] == "QueueDoesNotExist"


# ===========================================================================
# AddPermission
# ===========================================================================
class TestAddPermission:
    def test_add_permission_success(self, sqs_wrapper):
        with Stubber(sqs_wrapper.sqs_client) as stubber:
            stubber.add_response(
                "add_permission",
                {},
                expected_params={
                    "QueueUrl": QUEUE_URL,
                    "Label": "AllowExternalSend",
                    "AWSAccountIds": [ACCOUNT_ID],
                    "Actions": ["SendMessage"],
                },
            )
            sqs_wrapper.add_permission(
                QUEUE_URL,
                label="AllowExternalSend",
                aws_account_ids=[ACCOUNT_ID],
                actions=["SendMessage"],
            )

    def test_add_permission_error(self, sqs_wrapper):
        with Stubber(sqs_wrapper.sqs_client) as stubber:
            stubber.add_client_error(
                "add_permission",
                service_error_code="OverLimit",
                service_message="Maximum number of permissions reached.",
                expected_params={
                    "QueueUrl": QUEUE_URL,
                    "Label": "AllowExternalSend",
                    "AWSAccountIds": [ACCOUNT_ID],
                    "Actions": ["SendMessage"],
                },
            )
            with pytest.raises(ClientError) as exc_info:
                sqs_wrapper.add_permission(
                    QUEUE_URL,
                    label="AllowExternalSend",
                    aws_account_ids=[ACCOUNT_ID],
                    actions=["SendMessage"],
                )
            assert exc_info.value.response["Error"]["Code"] == "OverLimit"


# ===========================================================================
# RemovePermission
# ===========================================================================
class TestRemovePermission:
    def test_remove_permission_success(self, sqs_wrapper):
        with Stubber(sqs_wrapper.sqs_client) as stubber:
            stubber.add_response(
                "remove_permission",
                {},
                expected_params={
                    "QueueUrl": QUEUE_URL,
                    "Label": "AllowExternalSend",
                },
            )
            sqs_wrapper.remove_permission(QUEUE_URL, label="AllowExternalSend")

    def test_remove_permission_error(self, sqs_wrapper):
        with Stubber(sqs_wrapper.sqs_client) as stubber:
            stubber.add_client_error(
                "remove_permission",
                service_error_code="QueueDoesNotExist",
                service_message="The specified queue does not exist.",
                expected_params={
                    "QueueUrl": QUEUE_URL,
                    "Label": "AllowExternalSend",
                },
            )
            with pytest.raises(ClientError) as exc_info:
                sqs_wrapper.remove_permission(QUEUE_URL, label="AllowExternalSend")
            assert exc_info.value.response["Error"]["Code"] == "QueueDoesNotExist"


# ===========================================================================
# ChangeMessageVisibility
# ===========================================================================
class TestChangeMessageVisibility:
    def test_change_message_visibility_success(self, sqs_wrapper):
        with Stubber(sqs_wrapper.sqs_client) as stubber:
            stubber.add_response(
                "change_message_visibility",
                {},
                expected_params={
                    "QueueUrl": QUEUE_URL,
                    "ReceiptHandle": RECEIPT_HANDLE,
                    "VisibilityTimeout": 120,
                },
            )
            sqs_wrapper.change_message_visibility(
                QUEUE_URL, RECEIPT_HANDLE, visibility_timeout=120
            )

    def test_change_message_visibility_error(self, sqs_wrapper):
        with Stubber(sqs_wrapper.sqs_client) as stubber:
            stubber.add_client_error(
                "change_message_visibility",
                service_error_code="MessageNotInflight",
                service_message="Message is not in flight.",
                expected_params={
                    "QueueUrl": QUEUE_URL,
                    "ReceiptHandle": RECEIPT_HANDLE,
                    "VisibilityTimeout": 120,
                },
            )
            with pytest.raises(ClientError) as exc_info:
                sqs_wrapper.change_message_visibility(
                    QUEUE_URL, RECEIPT_HANDLE, visibility_timeout=120
                )
            assert exc_info.value.response["Error"]["Code"] == "MessageNotInflight"


# ===========================================================================
# PurgeQueue
# ===========================================================================
class TestPurgeQueue:
    def test_purge_queue_success(self, sqs_wrapper):
        with Stubber(sqs_wrapper.sqs_client) as stubber:
            stubber.add_response(
                "purge_queue",
                {},
                expected_params={"QueueUrl": QUEUE_URL},
            )
            sqs_wrapper.purge_queue(QUEUE_URL)

    def test_purge_queue_error(self, sqs_wrapper):
        with Stubber(sqs_wrapper.sqs_client) as stubber:
            stubber.add_client_error(
                "purge_queue",
                service_error_code="PurgeQueueInProgress",
                service_message="Purge already in progress.",
                expected_params={"QueueUrl": QUEUE_URL},
            )
            with pytest.raises(ClientError) as exc_info:
                sqs_wrapper.purge_queue(QUEUE_URL)
            assert exc_info.value.response["Error"]["Code"] == "PurgeQueueInProgress"


# ===========================================================================
# ListDeadLetterSourceQueues
# ===========================================================================
class TestListDeadLetterSourceQueues:
    def test_list_dead_letter_source_queues_success(self, sqs_wrapper):
        with Stubber(sqs_wrapper.sqs_client) as stubber:
            stubber.add_response(
                "list_dead_letter_source_queues",
                {"queueUrls": [QUEUE_URL]},
                expected_params={"QueueUrl": DLQ_URL},
            )
            result = sqs_wrapper.list_dead_letter_source_queues(DLQ_URL)
            assert result == [QUEUE_URL]

    def test_list_dead_letter_source_queues_error(self, sqs_wrapper):
        with Stubber(sqs_wrapper.sqs_client) as stubber:
            stubber.add_client_error(
                "list_dead_letter_source_queues",
                service_error_code="QueueDoesNotExist",
                service_message="The specified queue does not exist.",
                expected_params={"QueueUrl": DLQ_URL},
            )
            with pytest.raises(ClientError) as exc_info:
                sqs_wrapper.list_dead_letter_source_queues(DLQ_URL)
            assert exc_info.value.response["Error"]["Code"] == "QueueDoesNotExist"


# ===========================================================================
# StartMessageMoveTask
# ===========================================================================
class TestStartMessageMoveTask:
    def test_start_message_move_task_success(self, sqs_wrapper):
        with Stubber(sqs_wrapper.sqs_client) as stubber:
            stubber.add_response(
                "start_message_move_task",
                {"TaskHandle": TASK_HANDLE},
                expected_params={
                    "SourceArn": DLQ_ARN,
                    "DestinationArn": QUEUE_ARN,
                    "MaxNumberOfMessagesPerSecond": 5,
                },
            )
            handle = sqs_wrapper.start_message_move_task(
                source_arn=DLQ_ARN,
                destination_arn=QUEUE_ARN,
                max_number_of_messages_per_second=5,
            )
            assert handle == TASK_HANDLE

    def test_start_message_move_task_error(self, sqs_wrapper):
        with Stubber(sqs_wrapper.sqs_client) as stubber:
            stubber.add_client_error(
                "start_message_move_task",
                service_error_code="ResourceNotFoundException",
                service_message="Queue does not exist.",
                expected_params={
                    "SourceArn": DLQ_ARN,
                    "DestinationArn": QUEUE_ARN,
                    "MaxNumberOfMessagesPerSecond": 5,
                },
            )
            with pytest.raises(ClientError) as exc_info:
                sqs_wrapper.start_message_move_task(
                    source_arn=DLQ_ARN,
                    destination_arn=QUEUE_ARN,
                    max_number_of_messages_per_second=5,
                )
            assert (
                exc_info.value.response["Error"]["Code"]
                == "ResourceNotFoundException"
            )


# ===========================================================================
# ListMessageMoveTasks
# ===========================================================================
class TestListMessageMoveTasks:
    def test_list_message_move_tasks_success(self, sqs_wrapper):
        with Stubber(sqs_wrapper.sqs_client) as stubber:
            stubber.add_response(
                "list_message_move_tasks",
                {
                    "Results": [
                        {
                            "SourceArn": DLQ_ARN,
                            "DestinationArn": QUEUE_ARN,
                            "Status": "COMPLETED",
                            "ApproximateNumberOfMessagesMoved": 10,
                            "ApproximateNumberOfMessagesToMove": 0,
                            "MaxNumberOfMessagesPerSecond": 5,
                            "StartedTimestamp": 1684429053010,
                        }
                    ]
                },
                expected_params={"SourceArn": DLQ_ARN, "MaxResults": 10},
            )
            results = sqs_wrapper.list_message_move_tasks(
                source_arn=DLQ_ARN, max_results=10
            )
            assert len(results) == 1
            assert results[0]["Status"] == "COMPLETED"

    def test_list_message_move_tasks_error(self, sqs_wrapper):
        with Stubber(sqs_wrapper.sqs_client) as stubber:
            stubber.add_client_error(
                "list_message_move_tasks",
                service_error_code="ResourceNotFoundException",
                service_message="Queue does not exist.",
                expected_params={"SourceArn": DLQ_ARN, "MaxResults": 10},
            )
            with pytest.raises(ClientError) as exc_info:
                sqs_wrapper.list_message_move_tasks(
                    source_arn=DLQ_ARN, max_results=10
                )
            assert (
                exc_info.value.response["Error"]["Code"]
                == "ResourceNotFoundException"
            )
