# Amazon SNS CloudWatch Alarm Notification Specification

This document contains a draft specification for a code example scenario that demonstrates how to send a notification when a CloudWatch alarm fires. The scenario creates an Amazon SNS topic, subscribes an endpoint, configures topic attributes, creates a CloudWatch metric alarm whose action publishes to the SNS topic, manually publishes a test message, and verifies the alarm configuration. This is the canonical operational-alerting pattern that every cloud practitioner should know.

This specification should be reviewed for accuracy and correctness before proceeding to implementation.

**Services used:** Amazon Simple Notification Service (Amazon SNS), Amazon CloudWatch

---

### Resources

No prerequisite resources need to exist before the scenario runs. All AWS resources are created programmatically within the scenario and cleaned up at the end.

The scenario creates the following resources:
- One Amazon SNS standard topic
- One Amazon SNS subscription (email protocol)
- One Amazon CloudWatch metric alarm

### Relevant documentation

* [What is Amazon SNS?](https://docs.aws.amazon.com/sns/latest/dg/welcome.html)
* [Amazon SNS API Reference](https://docs.aws.amazon.com/sns/latest/api/Welcome.html)
* [What is Amazon CloudWatch?](https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/WhatIsCloudWatch.html)
* [Amazon CloudWatch API Reference](https://docs.aws.amazon.com/AmazonCloudWatch/latest/APIReference/Welcome.html)
* [Creating an Amazon SNS topic](https://docs.aws.amazon.com/sns/latest/dg/sns-create-topic.html)
* [Subscribing to an Amazon SNS topic](https://docs.aws.amazon.com/sns/latest/dg/sns-create-subscribe-endpoint-to-topic.html)
* [Using Amazon CloudWatch alarms](https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/AlarmThatSendsEmail.html)
* [PutMetricAlarm — AlarmActions](https://docs.aws.amazon.com/AmazonCloudWatch/latest/APIReference/API_PutMetricAlarm.html)

### API Actions Used

* [sns:CreateTopic](https://docs.aws.amazon.com/sns/latest/api/API_CreateTopic.html) — Create an SNS topic for alarm notifications.
* [sns:Subscribe](https://docs.aws.amazon.com/sns/latest/api/API_Subscribe.html) — Subscribe an email endpoint to the topic.
* [sns:GetSubscriptionAttributes](https://docs.aws.amazon.com/sns/latest/api/API_GetSubscriptionAttributes.html) — Check whether the email subscription is confirmed before publishing.
* [sns:SetTopicAttributes](https://docs.aws.amazon.com/sns/latest/api/API_SetTopicAttributes.html) — Set the topic's display name for human-friendly email subjects.
* [cloudwatch:PutMetricAlarm](https://docs.aws.amazon.com/AmazonCloudWatch/latest/APIReference/API_PutMetricAlarm.html) — Create a CloudWatch metric alarm that publishes to the SNS topic.
* [sns:Publish](https://docs.aws.amazon.com/sns/latest/api/API_Publish.html) — Publish a test notification to the topic to verify delivery.
* [cloudwatch:DescribeAlarms](https://docs.aws.amazon.com/AmazonCloudWatch/latest/APIReference/API_DescribeAlarms.html) — Describe the alarm to verify its configuration and current state.
* [cloudwatch:DeleteAlarms](https://docs.aws.amazon.com/AmazonCloudWatch/latest/APIReference/API_DeleteAlarms.html) — *(cleanup)* Delete the CloudWatch alarm.
* [sns:Unsubscribe](https://docs.aws.amazon.com/sns/latest/api/API_Unsubscribe.html) — *(cleanup)* Remove the subscription from the topic.
* [sns:DeleteTopic](https://docs.aws.amazon.com/sns/latest/api/API_DeleteTopic.html) — *(cleanup)* Delete the SNS topic.

---

## Scenario

This scenario demonstrates the canonical operational-alerting pattern: creating an SNS topic for notifications, subscribing an endpoint, configuring a CloudWatch metric alarm to publish to the topic when it fires, manually testing message delivery, and verifying the alarm configuration. All resources are created from scratch and cleaned up at the end.

The scenario program MUST use an **SNS client** for all SNS operations and a **CloudWatch client** for all CloudWatch operations.

### Setup

No prerequisite resources are required. The scenario creates everything it needs.

1. Initialize an **SNS client** and a **CloudWatch client**.
2. Generate a random suffix for this run and use it in the topic and alarm names (e.g., `alarm-notification-topic-<suffix>` and `high-cpu-alarm-<suffix>`). A timestamp is not unique enough: `CreateTopic` returns the existing topic when the name is already in use, so two runs that start in the same second would share a topic and one run's cleanup would delete the other run's resources.

### Step 1 — Create an SNS topic

Use `sns:CreateTopic` (via the SNS client) to create a standard SNS topic.

**Parameters:**
| Parameter | Value | Required |
|-----------|-------|----------|
| `Name` | A unique topic name (e.g., `alarm-notification-topic-<suffix>`) | Yes |

**Response:**
- `TopicArn` — The ARN of the newly created topic. Store this for subsequent calls.

**Output to user:**
```
Created SNS topic: alarm-notification-topic-<suffix>
Topic ARN: arn:aws:sns:<region>:<account-id>:alarm-notification-topic-<suffix>
```

### Step 2 — Subscribe an endpoint to the topic

Use `sns:Subscribe` (via the SNS client) to subscribe an email endpoint to the topic.

**Parameters:**
| Parameter | Value | Required |
|-----------|-------|----------|
| `TopicArn` | The ARN from Step 1 | Yes |
| `Protocol` | `email` | Yes |
| `Endpoint` | A user-provided or hard-coded email address | No (but required for email protocol) |
| `ReturnSubscriptionArn` | `true` | No |

**Response:**
- `SubscriptionArn` — The ARN of the subscription. For email protocol, this will be a real ARN (since `ReturnSubscriptionArn` is `true`), though the subscription remains in "PendingConfirmation" state until the subscriber confirms via email.

### Step 3 — Set topic display name

Use `sns:SetTopicAttributes` (via the SNS client) to set the `DisplayName` attribute on the topic.

### Step 4 — Create a CloudWatch metric alarm

Use `cloudwatch:PutMetricAlarm` (via the CloudWatch client) to create a metric alarm.

### Step 5 — Wait for the email subscription to be confirmed

Use `sns:GetSubscriptionAttributes` (via the SNS client) to poll the subscription until `PendingConfirmation` is `false`. SNS does not deliver to an email endpoint until the recipient confirms. Poll every few seconds, up to a timeout (default 300 seconds). The user can press Ctrl+C to skip waiting. If the wait times out or is skipped, the scenario skips Step 6 and says so.

### Step 6 — Publish a test notification

Use `sns:Publish` (via the SNS client) to publish a test message directly to the topic. The message and the output say that the message was sent directly by SNS and was not sent by the alarm, so the user knows this step verifies topic delivery and not the alarm.

### Step 7 — Describe the alarm and verify its configuration

Use `cloudwatch:DescribeAlarms` (via the CloudWatch client) to retrieve the alarm. The scenario reports a verification failure, and does not print a success message, when any of these is true:

- No alarm with this run's alarm name is returned.
- `ActionsEnabled` is not `true`.
- `AlarmActions` does not contain this run's topic ARN.

### Cleanup

Delete only the resources this run started to create. Track the alarm for cleanup from the moment the scenario calls `PutMetricAlarm`, and track the subscription and topic only after their calls return. If an early call fails, cleanup must not delete an alarm or topic that belongs to another run. Then delete the CloudWatch alarm, remove the subscription, and delete the SNS topic.

---

## Errors

| Action | Exception | Handling |
|--------|-----------|----------|
| `sns:CreateTopic` | `InvalidParameterException` | Notify the user that the topic name or attributes are invalid. |
| `sns:Subscribe` | `NotFoundException` | Notify the user that the specified topic ARN does not exist. |
| `sns:SetTopicAttributes` | `NotFoundException` | Notify the user that the specified topic ARN does not exist. |
| `cloudwatch:PutMetricAlarm` | `LimitExceededException` | Notify the user that the maximum number of alarms has been reached. |
| `sns:Publish` | `NotFoundException` | Notify the user that the specified topic ARN does not exist. |
| `cloudwatch:DescribeAlarms` | `InvalidNextTokenException` | Notify the user that the pagination token is invalid. |

---

## Metadata

| action / scenario | metadata file | metadata key |
|---|---|---|
| `CreateTopic` | sns_metadata.yaml | sns_CreateTopic |
| `Subscribe` | sns_metadata.yaml | sns_Subscribe |
| `SetTopicAttributes` | sns_metadata.yaml | sns_SetTopicAttributes |
| `PutMetricAlarm` | cloudwatch_metadata.yaml | cloudwatch_PutMetricAlarm |
| `Publish` | sns_metadata.yaml | sns_Publish |
| `DescribeAlarms` | cloudwatch_metadata.yaml | cloudwatch_DescribeAlarms |
| `SNS CloudWatch Alarm Notification Scenario` | sns_metadata.yaml | sns_Scenario_CloudWatchAlarmNotification |
