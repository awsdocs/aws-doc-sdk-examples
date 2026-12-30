# Amazon SQS Dead Letter Queue Management and Queue Administration Specification

This specification describes a Basics scenario for Amazon Simple Queue Service (Amazon SQS) that demonstrates dead letter queue (DLQ) management, queue tagging for cost allocation, queue permission sharing, message visibility management, and DLQ message redrive. The scenario covers 10 SQS API operations that are NOT already covered by existing SDK code examples. The scenario is fully self-contained: it creates all prerequisite resources during setup, runs the demonstration, and cleans up all resources at the end. The scenario uses a try/finally pattern to ensure cleanup runs even if the demonstration fails.

**DRAFT — This specification is a draft and may be revised.**

### Resources

No additional resources beyond the SQS queues created during the scenario are required. All queues are created and destroyed using the SQS service client directly.

### Relevant documentation

- [What is Amazon SQS?](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/welcome.html)
- [Amazon SQS Dead Letter Queues](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/sqs-dead-letter-queues.html)
- [Configuring a Dead-Letter Queue Redrive](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/sqs-configure-dead-letter-queue-redrive.html)
- [Tagging Your Amazon SQS Queues](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/sqs-queue-tags.html)
- [Amazon SQS Visibility Timeout](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/sqs-visibility-timeout.html)
- [Overview of Managing Access Permissions to Your Amazon SQS Resource](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/sqs-overview-of-managing-access.html)
- [Amazon SQS API Reference](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/APIReference/Welcome.html)

### API Actions Used

- [TagQueue](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/APIReference/API_TagQueue.html) — Add cost allocation tags to a queue.
- [ListQueueTags](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/APIReference/API_ListQueueTags.html) — List all tags on a queue.
- [UntagQueue](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/APIReference/API_UntagQueue.html) — Remove tags from a queue.
- [AddPermission](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/APIReference/API_AddPermission.html) — Grant another AWS account permission to perform actions on the queue.
- [RemovePermission](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/APIReference/API_RemovePermission.html) — Revoke a previously granted permission from the queue.
- [ChangeMessageVisibility](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/APIReference/API_ChangeMessageVisibility.html) — Change the visibility timeout of a received message.
- [PurgeQueue](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/APIReference/API_PurgeQueue.html) — Delete all messages from a queue.
- [ListDeadLetterSourceQueues](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/APIReference/API_ListDeadLetterSourceQueues.html) — List queues that have a specific dead letter queue configured.
- [StartMessageMoveTask](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/APIReference/API_StartMessageMoveTask.html) — Start an asynchronous task to redrive messages from a DLQ back to a source or custom destination queue.
- [ListMessageMoveTasks](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/APIReference/API_ListMessageMoveTasks.html) — List recent message movement tasks for a DLQ.

**Supporting operations (used in setup/cleanup but already covered by existing examples):** CreateQueue, SetQueueAttributes, GetQueueAttributes, SendMessage, ReceiveMessage, DeleteMessage, DeleteQueue.

## Scenario

This scenario demonstrates a real-world SQS queue administration workflow. The user creates a primary queue and a dead letter queue, configures the DLQ relationship, tags queues for cost allocation, manages queue-level permissions, processes messages with visibility timeout extensions, purges a queue, and uses the DLQ redrive feature to recover failed messages. At the end, all resources are cleaned up.

### Setup

- **Create a Dead Letter Queue (DLQ):** Call `CreateQueue` to create a standard queue that will serve as the dead letter queue (e.g., `sqs-basics-dlq-{unique-suffix}`).
- **Get the DLQ ARN:** Call `GetQueueAttributes` on the DLQ to retrieve its ARN (attribute name: `QueueArn`).
- **Create a Source Queue with Redrive Policy:** Call `CreateQueue` to create a standard source queue (e.g., `sqs-basics-source-{unique-suffix}`). Then call `SetQueueAttributes` on the source queue to set the `RedrivePolicy` attribute. The redrive policy is a JSON string containing `deadLetterTargetArn` (the DLQ ARN) and `maxReceiveCount` set to `2` (messages are moved to the DLQ after 2 failed receive attempts).
- **Display:** Print the source queue URL, DLQ URL, and confirm the DLQ relationship is configured.

All queue names should include a unique suffix (e.g., a short UUID or timestamp) to avoid name collisions across concurrent runs.

### Step 1: Tag Queues for Cost Allocation

- **Description:** Demonstrate adding cost allocation tags to SQS queues. Tags help categorize queues for billing, organizational tracking, and access control.
- **Action:** Call `TagQueue` on the source queue with the following tags:
  - `Environment` = `Development`
  - `Project` = `SQS-Basics-Demo`
  - `Team` = `CloudEngineering`
- **Action:** Call `TagQueue` on the DLQ with the following tags:
  - `Environment` = `Development`
  - `Project` = `SQS-Basics-Demo`
  - `QueueType` = `DeadLetterQueue`
- **Display:** Print a confirmation that tags were applied to both queues.

### Step 2: Verify and Manage Queue Tags

- **Description:** Demonstrate listing and verifying tags, and then removing specific tags from a queue.
- **Action:** Call `ListQueueTags` on the source queue. Display all key-value pairs returned in the `Tags` map.
- **Action:** Call `ListQueueTags` on the DLQ. Display all key-value pairs returned in the `Tags` map.
- **Action:** Call `UntagQueue` on the source queue to remove the `Team` tag (pass `TagKeys` = `["Team"]`).
- **Action:** Call `ListQueueTags` on the source queue again to confirm the `Team` tag was removed.
- **Display:** Show the before and after tag state for the source queue.

### Step 3: Manage Queue Permissions

- **Description:** Demonstrate granting and revoking queue-level permissions. The `AddPermission` API generates a resource-based policy statement that allows a specified AWS account to perform specific actions on the queue.
- **Action:** Call `AddPermission` on the source queue with:
  - `Label` = `AllowExternalSend`
  - `AWSAccountIds` = a list containing the current account's own account ID (retrieved from `STS GetCallerIdentity` or similar)
  - `Actions` = `["SendMessage", "ReceiveMessage"]`
- **Display:** Print a confirmation that the permission was added with the label `AllowExternalSend`.
- **Note:** Explain to the user that in a real-world scenario, the `AWSAccountIds` would be the account ID of a different AWS account that needs access to the queue. For demonstration purposes, the scenario uses the current account ID.
- **Action:** Call `RemovePermission` on the source queue with `Label` = `AllowExternalSend`.
- **Display:** Print a confirmation that the permission was removed.

### Step 4: Send Messages and Demonstrate Visibility Timeout Management

- **Description:** Demonstrate receiving a message and extending its visibility timeout to allow more processing time. The visibility timeout determines how long a message is hidden from other consumers after being received.
- **Action (setup for this step):** Call `SendMessage` to send 3 messages to the source queue with bodies like `Message 1 for visibility demo`, `Message 2 for visibility demo`, `Message 3 for visibility demo`.
- **Action:** Call `ReceiveMessage` to receive one message from the source queue (with `MaxNumberOfMessages` = 1 and `VisibilityTimeout` = 10).
- **Display:** Print the received message body and its receipt handle.
- **Action:** Call `ChangeMessageVisibility` on the received message with:
  - `QueueUrl` = source queue URL
  - `ReceiptHandle` = the receipt handle from the received message
  - `VisibilityTimeout` = 120 (extend to 2 minutes)
- **Display:** Explain that the visibility timeout was extended from 10 seconds to 120 seconds, giving the consumer more time to process the message before it becomes visible again.
- **Action:** Call `DeleteMessage` to delete the processed message (using the receipt handle).
- **Display:** Print confirmation that the message was processed and deleted.

### Step 5: Simulate DLQ Message Flow and Inspect DLQ Relationships

- **Description:** Demonstrate how messages end up in the dead letter queue and how to inspect DLQ relationships. Messages are moved to the DLQ when they exceed the `maxReceiveCount` in the redrive policy.
- **Action (simulate failed processing):** Call `SendMessage` to send a message to the source queue with body `Message for DLQ demonstration`.
- **Action:** Call `ReceiveMessage` on the source queue to receive the message (this is receive attempt 1 of 2). Do NOT delete it — let the visibility timeout expire.
- **Display:** Explain that the message was received but not deleted, simulating a processing failure.
- **Action:** Wait briefly (a few seconds), then call `ReceiveMessage` again on the source queue to receive the same message (receive attempt 2 of 2). Again, do NOT delete it.
- **Display:** Explain that the message was received a second time but not deleted. Since `maxReceiveCount` is 2, the message will now be moved to the DLQ.
- **Note:** The scenario should set a very short `VisibilityTimeout` (e.g., 1 second) on these ReceiveMessage calls so the message returns quickly.
- **Action:** Wait a few seconds for the message to be moved to the DLQ.
- **Action:** Call `ListDeadLetterSourceQueues` on the DLQ queue URL. The response contains a list of source queue URLs that have this queue configured as their DLQ.
  - `QueueUrl` = DLQ URL
- **Display:** Print the list of source queues returned. Confirm the source queue appears in the list.
- **Action:** Call `ReceiveMessage` on the DLQ to verify the message arrived. Display the message body.

### Step 6: Redrive Messages from DLQ

- **Description:** Demonstrate using the DLQ redrive feature to move messages from the DLQ back to the original source queue. This is a critical operational recovery workflow.
- **Action:** First, send a few more messages to the DLQ to have a meaningful redrive. Call `SendMessage` to send 2 additional messages directly to the source queue, and let them fail to the DLQ by receiving and not deleting them (following the same pattern as Step 5). Alternatively, for efficiency, send 2 messages directly to the DLQ to simulate messages that need redriving.
- **Note:** For simplicity and reliability, the scenario should send 2-3 messages directly to the DLQ queue URL using `SendMessage`. While in production messages arrive in the DLQ through the redrive policy, sending directly is acceptable for this demonstration of the redrive API.
- **Action:** Call `StartMessageMoveTask` with:
  - `SourceArn` = the DLQ ARN
  - `DestinationArn` = the source queue ARN (optional; if omitted, messages return to their original source queues)
  - `MaxNumberOfMessagesPerSecond` = 5
- **Display:** Print the `TaskHandle` returned and explain that the message redrive task has started asynchronously.
- **Action:** Call `ListMessageMoveTasks` with:
  - `SourceArn` = the DLQ ARN
  - `MaxResults` = 10
- **Display:** For each task in the `Results` list, print:
  - `Status` (e.g., RUNNING, COMPLETED, CANCELLING, CANCELLED, FAILED)
  - `SourceArn`
  - `DestinationArn`
  - `ApproximateNumberOfMessagesMoved`
  - `ApproximateNumberOfMessagesToMove`
  - `MaxNumberOfMessagesPerSecond`
  - `StartedTimestamp`
- **Action:** Poll `ListMessageMoveTasks` periodically (e.g., every 2 seconds) until the task status changes to `COMPLETED` or `FAILED`. Set a maximum polling time (e.g., 60 seconds) to avoid infinite loops.
- **Display:** Print the final task status and the number of messages moved.

### Step 7: Purge the Source Queue

- **Description:** Demonstrate purging all remaining messages from the source queue. `PurgeQueue` deletes all messages (including in-flight messages) and takes up to 60 seconds to complete.
- **Action:** Call `PurgeQueue` on the source queue URL.
- **Display:** Print a confirmation that the purge was initiated. Note that the purge may take up to 60 seconds and messages sent before the purge call may still be received but will be deleted within one minute.

### Cleanup

- **Description:** Delete all queues created during the scenario. Each deletion is attempted independently so that one failure does not prevent cleanup of remaining resources.
- **Action:** Call `DeleteQueue` on the source queue URL. Print confirmation or error.
- **Action:** Call `DeleteQueue` on the DLQ queue URL. Print confirmation or error.
- **Requirement:** Cleanup MUST run even if the scenario fails. Use a try/finally pattern. If a `QueueDoesNotExist` error occurs during cleanup, treat it as already deleted rather than an error.
- **Display:** Print a summary of cleanup actions.

### Outcome

After running this scenario, the user will have learned how to:
1. Tag SQS queues for cost allocation and organizational tracking using `TagQueue`, `ListQueueTags`, and `UntagQueue`.
2. Manage queue-level permissions using `AddPermission` and `RemovePermission`.
3. Extend message processing time using `ChangeMessageVisibility`.
4. Inspect dead letter queue relationships using `ListDeadLetterSourceQueues`.
5. Recover failed messages from a DLQ using `StartMessageMoveTask` and `ListMessageMoveTasks`.
6. Clear all messages from a queue using `PurgeQueue`.

## Errors

| Action | Error | Handling |
|-|-|-|
| `TagQueue` | `QueueDoesNotExist` | Notify the user that the specified queue does not exist and stop the scenario. |
| `ListQueueTags` | `QueueDoesNotExist` | Notify the user that the specified queue does not exist and stop the scenario. |
| `UntagQueue` | `QueueDoesNotExist` | Notify the user that the specified queue does not exist and stop the scenario. |
| `AddPermission` | `OverLimit` | Notify the user that the maximum number of permissions for the queue has been reached. Display the error message and stop the scenario. |
| `RemovePermission` | `QueueDoesNotExist` | Notify the user that the specified queue does not exist and stop the scenario. |
| `ChangeMessageVisibility` | `MessageNotInflight` | Notify the user that the message is not currently in flight (it may have already been deleted or its visibility timeout already expired). Display the error and continue. |
| `PurgeQueue` | `PurgeQueueInProgress` | Notify the user that a purge is already in progress for this queue (only one purge per 60 seconds). Display the error and continue. |
| `ListDeadLetterSourceQueues` | `QueueDoesNotExist` | Notify the user that the specified DLQ does not exist and stop the scenario. |
| `StartMessageMoveTask` | `ResourceNotFoundException` | Notify the user that the specified DLQ or source queue does not exist. Display the error message and stop the scenario. |
| `ListMessageMoveTasks` | `ResourceNotFoundException` | Notify the user that the specified queue does not exist. Display the error message and continue. |

## Metadata

| action / scenario | metadata file | metadata key |
|-|-|-|
| `TagQueue` | sqs_metadata.yaml | sqs_TagQueue |
| `ListQueueTags` | sqs_metadata.yaml | sqs_ListQueueTags |
| `UntagQueue` | sqs_metadata.yaml | sqs_UntagQueue |
| `AddPermission` | sqs_metadata.yaml | sqs_AddPermission |
| `RemovePermission` | sqs_metadata.yaml | sqs_RemovePermission |
| `ChangeMessageVisibility` | sqs_metadata.yaml | sqs_ChangeMessageVisibility |
| `PurgeQueue` | sqs_metadata.yaml | sqs_PurgeQueue |
| `ListDeadLetterSourceQueues` | sqs_metadata.yaml | sqs_ListDeadLetterSourceQueues |
| `StartMessageMoveTask` | sqs_metadata.yaml | sqs_StartMessageMoveTask |
| `ListMessageMoveTasks` | sqs_metadata.yaml | sqs_ListMessageMoveTasks |
| `SQS DLQ Management Scenario` | sqs_metadata.yaml | sqs_Scenario |
