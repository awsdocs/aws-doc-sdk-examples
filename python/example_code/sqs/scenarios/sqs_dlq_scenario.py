# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

"""
Amazon SQS Dead Letter Queue Management and Queue Administration Scenario

This scenario demonstrates a real-world SQS queue administration workflow:
1. Create a source queue and a dead letter queue with a redrive policy.
2. Tag queues for cost allocation, then verify and manage tags.
3. Grant and revoke queue-level permissions.
4. Send messages and manage message visibility timeouts.
5. Simulate DLQ message flow and inspect DLQ relationships.
6. Redrive messages from the DLQ back to the source queue.
7. Purge the source queue.
8. Clean up all resources.
"""

import json
import logging
import sys
import os
import time
import uuid

import boto3

# Add parent folder to sys.path so we can import the wrapper.
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqs_wrapper import SqsWrapper

logger = logging.getLogger(__name__)


# snippet-start:[python.example_code.sqs.SqsScenario]
class SqsDlqScenario:
    """Runs an interactive SQS DLQ management and queue administration scenario."""

    def __init__(self, sqs_wrapper: SqsWrapper, sts_client: boto3.client) -> None:
        """
        Initializes the scenario.

        :param sqs_wrapper: An SqsWrapper instance for SQS operations.
        :param sts_client: A Boto3 STS client to retrieve account info.
        """
        self.sqs_wrapper = sqs_wrapper
        self.sts_client = sts_client
        self.unique_suffix = uuid.uuid4().hex[:8]
        self.source_queue_url = None
        self.dlq_url = None
        self.dlq_arn = None
        self.source_queue_arn = None

    def run_scenario(self) -> None:
        """Runs the full DLQ management scenario."""
        print("-" * 68)
        print("Welcome to the Amazon SQS DLQ Management and Queue Admin Scenario!")
        print("-" * 68)

        try:
            self._setup()
            self._step1_tag_queues()
            self._step2_manage_tags()
            self._step3_manage_permissions()
            self._step4_visibility_timeout()
            self._step5_dlq_flow()
            self._step6_redrive_messages()
            self._step7_purge_queue()
        finally:
            self._cleanup()

        print("\n" + "-" * 68)
        print("SQS DLQ Management Scenario completed successfully!")
        print("-" * 68)

    # ------------------------------------------------------------------
    # Setup
    # ------------------------------------------------------------------
    def _setup(self) -> None:
        """Creates the DLQ and source queue with a redrive policy."""
        print("\n--- Setup ---")

        dlq_name = f"sqs-basics-dlq-{self.unique_suffix}"
        print(f"Creating dead letter queue: {dlq_name}")
        self.dlq_url = self.sqs_wrapper.create_queue(dlq_name)
        print(f"  DLQ URL: {self.dlq_url}")

        # Get DLQ ARN
        attrs = self.sqs_wrapper.get_queue_attributes(
            self.dlq_url, ["QueueArn"]
        )
        self.dlq_arn = attrs["QueueArn"]
        print(f"  DLQ ARN: {self.dlq_arn}")

        source_name = f"sqs-basics-source-{self.unique_suffix}"
        print(f"\nCreating source queue: {source_name}")
        self.source_queue_url = self.sqs_wrapper.create_queue(source_name)
        print(f"  Source queue URL: {self.source_queue_url}")

        # Set redrive policy on the source queue
        redrive_policy = json.dumps(
            {"deadLetterTargetArn": self.dlq_arn, "maxReceiveCount": "2"}
        )
        self.sqs_wrapper.set_queue_attributes(
            self.source_queue_url, {"RedrivePolicy": redrive_policy}
        )
        print("  Redrive policy configured: maxReceiveCount=2")

        # Get source queue ARN
        src_attrs = self.sqs_wrapper.get_queue_attributes(
            self.source_queue_url, ["QueueArn"]
        )
        self.source_queue_arn = src_attrs["QueueArn"]
        print(f"  Source queue ARN: {self.source_queue_arn}")

        print("\nSetup complete. DLQ relationship is configured.")

    # ------------------------------------------------------------------
    # Step 1: Tag Queues
    # ------------------------------------------------------------------
    def _step1_tag_queues(self) -> None:
        """Demonstrates adding cost allocation tags to queues."""
        print("\n--- Step 1: Tag Queues for Cost Allocation ---")

        source_tags = {
            "Environment": "Development",
            "Project": "SQS-Basics-Demo",
            "Team": "CloudEngineering",
        }
        self.sqs_wrapper.tag_queue(self.source_queue_url, source_tags)
        print(f"  Tagged source queue with: {source_tags}")

        dlq_tags = {
            "Environment": "Development",
            "Project": "SQS-Basics-Demo",
            "QueueType": "DeadLetterQueue",
        }
        self.sqs_wrapper.tag_queue(self.dlq_url, dlq_tags)
        print(f"  Tagged DLQ with: {dlq_tags}")

        print("  Tags applied to both queues.")

    # ------------------------------------------------------------------
    # Step 2: Manage Tags
    # ------------------------------------------------------------------
    def _step2_manage_tags(self) -> None:
        """Demonstrates listing and removing queue tags."""
        print("\n--- Step 2: Verify and Manage Queue Tags ---")

        print("\n  Source queue tags:")
        source_tags = self.sqs_wrapper.list_queue_tags(self.source_queue_url)
        for key, value in source_tags.items():
            print(f"    {key} = {value}")

        print("\n  DLQ tags:")
        dlq_tags = self.sqs_wrapper.list_queue_tags(self.dlq_url)
        for key, value in dlq_tags.items():
            print(f"    {key} = {value}")

        print("\n  Removing 'Team' tag from source queue...")
        self.sqs_wrapper.untag_queue(self.source_queue_url, ["Team"])

        print("\n  Source queue tags after removal:")
        updated_tags = self.sqs_wrapper.list_queue_tags(self.source_queue_url)
        for key, value in updated_tags.items():
            print(f"    {key} = {value}")

        print("  Confirmed: 'Team' tag removed.")

    # ------------------------------------------------------------------
    # Step 3: Manage Permissions
    # ------------------------------------------------------------------
    def _step3_manage_permissions(self) -> None:
        """Demonstrates granting and revoking queue-level permissions."""
        print("\n--- Step 3: Manage Queue Permissions ---")

        # Get current account ID
        identity = self.sts_client.get_caller_identity()
        account_id = identity["Account"]
        print(f"  Current account ID: {account_id}")

        print("  Adding permission 'AllowExternalSend'...")
        print(
            "  Note: In production, AWSAccountIds would be a different account."
        )
        self.sqs_wrapper.add_permission(
            self.source_queue_url,
            label="AllowExternalSend",
            aws_account_ids=[account_id],
            actions=["SendMessage", "ReceiveMessage"],
        )
        print("  Permission 'AllowExternalSend' added successfully.")

        print("\n  Removing permission 'AllowExternalSend'...")
        self.sqs_wrapper.remove_permission(
            self.source_queue_url, label="AllowExternalSend"
        )
        print("  Permission 'AllowExternalSend' removed successfully.")

    # ------------------------------------------------------------------
    # Step 4: Visibility Timeout Management
    # ------------------------------------------------------------------
    def _step4_visibility_timeout(self) -> None:
        """Demonstrates receiving a message and extending its visibility timeout."""
        print("\n--- Step 4: Message Visibility Timeout Management ---")

        # Send 3 messages
        for i in range(1, 4):
            self.sqs_wrapper.send_message(
                self.source_queue_url,
                f"Message {i} for visibility demo",
            )
        print("  Sent 3 messages to the source queue.")

        # Receive one message with a short visibility timeout
        print("\n  Receiving one message with VisibilityTimeout=10...")
        messages = self.sqs_wrapper.receive_messages(
            self.source_queue_url, max_number=1, visibility_timeout=10
        )
        if messages:
            msg = messages[0]
            receipt_handle = msg["ReceiptHandle"]
            print(f"  Received message: '{msg['Body']}'")
            print(f"  ReceiptHandle: {receipt_handle[:40]}...")

            # Extend visibility timeout
            print("\n  Extending visibility timeout to 120 seconds...")
            self.sqs_wrapper.change_message_visibility(
                self.source_queue_url, receipt_handle, visibility_timeout=120
            )
            print(
                "  Visibility timeout extended from 10 to 120 seconds."
            )
            print(
                "  The consumer has more time to process the message "
                "before it becomes visible again."
            )

            # Delete the processed message
            self.sqs_wrapper.delete_message(
                self.source_queue_url, receipt_handle
            )
            print("  Message processed and deleted.")
        else:
            print("  No messages received.")

        # Clean up remaining messages from the source queue for a clean Step 5
        for _ in range(5):
            remaining = self.sqs_wrapper.receive_messages(
                self.source_queue_url, max_number=10, visibility_timeout=0
            )
            if not remaining:
                break
            for m in remaining:
                self.sqs_wrapper.delete_message(
                    self.source_queue_url, m["ReceiptHandle"]
                )

    # ------------------------------------------------------------------
    # Step 5: DLQ Message Flow
    # ------------------------------------------------------------------
    def _step5_dlq_flow(self) -> None:
        """Simulates failed processing so messages move to the DLQ."""
        print("\n--- Step 5: Simulate DLQ Message Flow ---")

        self.sqs_wrapper.send_message(
            self.source_queue_url, "Message for DLQ demonstration"
        )
        print("  Sent 'Message for DLQ demonstration' to source queue.")

        # Receive attempt 1 — do NOT delete
        print("\n  Receive attempt 1 of 2 (not deleting — simulates failure)...")
        msgs = self.sqs_wrapper.receive_messages(
            self.source_queue_url, max_number=1, visibility_timeout=1
        )
        if msgs:
            print(f"  Received: '{msgs[0]['Body']}' — not deleted.")
        else:
            print("  No message received on attempt 1.")

        print("  Waiting for visibility timeout to expire...")
        time.sleep(3)

        # Receive attempt 2 — do NOT delete
        print("  Receive attempt 2 of 2 (not deleting — simulates failure)...")
        msgs = self.sqs_wrapper.receive_messages(
            self.source_queue_url, max_number=1, visibility_timeout=1
        )
        if msgs:
            print(f"  Received: '{msgs[0]['Body']}' — not deleted.")
        else:
            print("  No message received on attempt 2.")

        print(
            "  maxReceiveCount (2) reached. Message will be moved to the DLQ."
        )
        print("  Waiting for the message to arrive in the DLQ...")
        time.sleep(5)

        # List DLQ source queues
        print("\n  Listing dead letter source queues...")
        source_queues = self.sqs_wrapper.list_dead_letter_source_queues(
            self.dlq_url
        )
        for sq in source_queues:
            print(f"    Source queue: {sq}")
        print(f"  Found {len(source_queues)} source queue(s) for this DLQ.")

        # Verify message in DLQ
        print("\n  Checking DLQ for the message...")
        dlq_msgs = self.sqs_wrapper.receive_messages(
            self.dlq_url, max_number=10, visibility_timeout=0
        )
        if dlq_msgs:
            for dm in dlq_msgs:
                print(f"  DLQ message: '{dm['Body']}'")
        else:
            print("  No messages found in DLQ yet (may still be in transit).")

    # ------------------------------------------------------------------
    # Step 6: Redrive Messages from DLQ
    # ------------------------------------------------------------------
    def _step6_redrive_messages(self) -> None:
        """Demonstrates using the DLQ redrive feature."""
        print("\n--- Step 6: Redrive Messages from DLQ ---")

        # Send additional messages directly to the DLQ for a meaningful redrive
        for i in range(1, 3):
            self.sqs_wrapper.send_message(
                self.dlq_url, f"DLQ test message {i} for redrive"
            )
        print("  Sent 2 additional messages directly to the DLQ.")

        # Start message move task
        print("\n  Starting message move task...")
        task_handle = self.sqs_wrapper.start_message_move_task(
            source_arn=self.dlq_arn,
            destination_arn=self.source_queue_arn,
            max_number_of_messages_per_second=5,
        )
        print(f"  TaskHandle: {task_handle[:50]}...")
        print("  Message redrive task started asynchronously.")

        # List message move tasks
        print("\n  Listing message move tasks...")
        tasks = self.sqs_wrapper.list_message_move_tasks(
            source_arn=self.dlq_arn, max_results=10
        )
        for task in tasks:
            print(f"    Status: {task.get('Status', 'N/A')}")
            print(f"    SourceArn: {task.get('SourceArn', 'N/A')}")
            print(f"    DestinationArn: {task.get('DestinationArn', 'N/A')}")
            print(
                f"    Messages moved: "
                f"{task.get('ApproximateNumberOfMessagesMoved', 0)}"
            )
            print(
                f"    Messages to move: "
                f"{task.get('ApproximateNumberOfMessagesToMove', 0)}"
            )
            print(
                f"    Rate: "
                f"{task.get('MaxNumberOfMessagesPerSecond', 'N/A')} msg/sec"
            )
            print(
                f"    Started: {task.get('StartedTimestamp', 'N/A')}"
            )
            print()

        # Poll until completed or timeout
        print("  Polling for task completion (up to 60 seconds)...")
        max_wait = 60
        elapsed = 0
        poll_interval = 2
        while elapsed < max_wait:
            tasks = self.sqs_wrapper.list_message_move_tasks(
                source_arn=self.dlq_arn, max_results=1
            )
            if tasks:
                status = tasks[0].get("Status", "UNKNOWN")
                moved = tasks[0].get("ApproximateNumberOfMessagesMoved", 0)
                print(f"    Status: {status} | Messages moved: {moved}")
                if status in ("COMPLETED", "FAILED"):
                    break
            time.sleep(poll_interval)
            elapsed += poll_interval

        if elapsed >= max_wait:
            print("  Polling timed out. Task may still be running.")
        else:
            final_status = tasks[0].get("Status", "UNKNOWN") if tasks else "UNKNOWN"
            final_moved = (
                tasks[0].get("ApproximateNumberOfMessagesMoved", 0) if tasks else 0
            )
            print(f"\n  Redrive complete. Final status: {final_status}")
            print(f"  Total messages moved: {final_moved}")

    # ------------------------------------------------------------------
    # Step 7: Purge Queue
    # ------------------------------------------------------------------
    def _step7_purge_queue(self) -> None:
        """Demonstrates purging all messages from a queue."""
        print("\n--- Step 7: Purge the Source Queue ---")

        self.sqs_wrapper.purge_queue(self.source_queue_url)
        print("  Purge initiated on the source queue.")
        print(
            "  Note: The purge may take up to 60 seconds. Messages sent before"
            " the purge call may still be received but will be deleted within"
            " one minute."
        )

    # ------------------------------------------------------------------
    # Cleanup
    # ------------------------------------------------------------------
    def _cleanup(self) -> None:
        """Deletes all resources created during the scenario."""
        print("\n--- Cleanup ---")

        if self.source_queue_url:
            try:
                self.sqs_wrapper.delete_queue(self.source_queue_url)
                print(f"  Deleted source queue: {self.source_queue_url}")
            except Exception as error:
                if "QueueDoesNotExist" in str(error) or "NonExistentQueue" in str(
                    error
                ):
                    print("  Source queue already deleted.")
                else:
                    logger.error("Error deleting source queue: %s", error)

        if self.dlq_url:
            try:
                self.sqs_wrapper.delete_queue(self.dlq_url)
                print(f"  Deleted DLQ: {self.dlq_url}")
            except Exception as error:
                if "QueueDoesNotExist" in str(error) or "NonExistentQueue" in str(
                    error
                ):
                    print("  DLQ already deleted.")
                else:
                    logger.error("Error deleting DLQ: %s", error)

        print("  Cleanup complete.")


# snippet-end:[python.example_code.sqs.SqsScenario]


def main() -> None:
    """Entry point for the SQS DLQ Management scenario."""
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")

    sqs_client = boto3.client("sqs")
    sts_client = boto3.client("sts")
    wrapper = SqsWrapper(sqs_client)

    scenario = SqsDlqScenario(wrapper, sts_client)
    scenario.run_scenario()


if __name__ == "__main__":
    main()
