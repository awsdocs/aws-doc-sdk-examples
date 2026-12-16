# Amazon Connect DescribeContact API Contact Lens Section Specification

This example shows how to read a contact's Contact Lens conversational analytics configuration from the `DescribeContact` API response. Previously, this configuration was available only in contact trace records and contact events. It is now returned in the `ContactLens` section of the `Contact` object, so one call returns both the contact metadata and the analytics settings.

## Purpose

Contact center developers and operations teams can retrieve a contact's analytics settings (language, redaction, sentiment, summarization, and channel analytics modes) with a single `DescribeContact` call. This removes the need to correlate data from contact trace records and contact events.

### Resources

The example needs an Amazon Connect instance with Contact Lens enabled, and a contact that was handled by a flow containing the **Set recording and analytics behavior** block with Contact Lens analytics enabled.

A CloudFormation stack provides these for testing. See `resources/cfn_template.yaml`. The stack creates:

- An Amazon Connect instance with Contact Lens enabled.
- A contact flow that enables Contact Lens conversational analytics for chat (language `en-US`, redaction enabled), sends a short message, and ends the contact.

The stack is a test fixture and is not created or deleted by the scenario. Amazon Connect limits how many instances an account can create or delete in 30 days, so the stack is deployed once and reused. The integration test uses it to start a chat contact on each run.

### Relevant documentation

- [DescribeContact](https://docs.aws.amazon.com/connect/latest/APIReference/API_DescribeContact.html)
- [ContactLens](https://docs.aws.amazon.com/connect/latest/APIReference/API_ContactLens.html)
- [Contact Lens conversational analytics](https://docs.aws.amazon.com/connect/latest/adminguide/analyze-conversations.html)
- [Set recording and analytics behavior](https://docs.aws.amazon.com/connect/latest/adminguide/set-recording-behavior.html)
- [Contact trace record data model](https://docs.aws.amazon.com/connect/latest/adminguide/ctr-data-model.html)

### API Actions Used

- [ListInstances](https://docs.aws.amazon.com/connect/latest/APIReference/API_ListInstances.html)
- [DescribeContact](https://docs.aws.amazon.com/connect/latest/APIReference/API_DescribeContact.html)

## Hello

The hello example lists the Amazon Connect instances in the account and Region with `ListInstances` and prints each instance's alias, ID, and status. It confirms that the caller's credentials and permissions work for Amazon Connect.

## Scenario

### Setup

1. List the Amazon Connect instances in the account and Region, and keep the ones with status `ACTIVE`.
2. If there are none, tell the user to create an instance (for example by deploying `resources/cfn_template.yaml`) and exit gracefully.
3. If there is one active instance, use it. If there are several, ask the user to choose one.
4. Ask the user for the ID of a contact that was handled by a flow with Contact Lens analytics enabled. If the user enters nothing, exit gracefully.

### Step 1: Call DescribeContact

Call `DescribeContact` with the `InstanceId` and `ContactId`. Display the contact ID, channel, and initiation method.

If the call fails with `ResourceNotFoundException`, explain that the contact or instance was not found, and that contacts are retained for 24 months. Exit gracefully.

### Step 2: Extract the Contact Lens configuration

The configuration is at `Contact.ContactLens.ConversationalAnalytics.Configuration`. If any level of that path is missing, tell the user the contact was not processed by a flow with Contact Lens analytics enabled, and exit gracefully.

Display whether analytics is enabled (`Enabled`).

### Step 3: Inspect the language configuration

Display `LanguageLocale` and, if present, `LanguageLocales`.

### Step 4: Inspect the redaction configuration

`RedactionConfiguration` contains `Behavior`, `Policy`, `Entities`, and `MaskMode`. Display each. Explain that checking `Entities` is how a developer confirms sensitive types, such as credit card numbers, are redacted.

### Step 5: Inspect the sentiment configuration

`SentimentConfiguration` contains `Behavior`. Display it.

### Step 6: Inspect the summary configuration

`SummaryConfiguration` contains `SummaryModes`. Display the modes, or note that none are configured.

### Step 7: Inspect the channel configuration

`ChannelConfiguration` contains `AnalyticsModes`. Display the modes, or note that none are configured.

### Step 8: Display the complete configuration

Display a summary of every setting above.

### Cleanup

The scenario creates no resources and has nothing to clean up. The CloudFormation stack is a long-lived test fixture. To remove it, delete the stack with `aws cloudformation delete-stack`. Deleting an Amazon Connect instance counts toward the account's 30-day instance limit.

### Outcome

The user has retrieved the Contact Lens configuration from `DescribeContact`, inspected each part of it, and seen how to check a contact's analytics settings programmatically.

## Errors

| Action | Exception | Handling |
|--------|-----------|----------|
| `ListInstances` | Any `ClientError` | Display a message about checking IAM permissions and exit. |
| `DescribeContact` | `ResourceNotFoundException` | Explain that the contact or instance was not found, that retention is 24 months, and exit. |
| `DescribeContact` | Any other `ClientError` | Display the error message and exit. |

## Integration test

The integration test uses the CloudFormation stack above. On each run it:

1. Reads the stack outputs (`InstanceId`, `ContactFlowId`). It skips if the stack is not deployed.
2. Starts a chat contact on the flow (`StartChatContact`) and creates the customer connection (`CreateParticipantConnection`). Amazon Connect runs a chat's flow only after the customer's WebSocket subscribes to the `aws/chat` topic, so the test opens the WebSocket, sends a message (`SendMessage`), and waits for the flow to end the chat.
3. Polls `DescribeContact` until the Contact Lens configuration appears or a timeout is reached.
4. Runs the scenario with mocked input, and checks the output.

## Metadata

| Action/Scenario | Metadata File | Metadata Key |
|-----------------|---------------|--------------|
| Hello Amazon Connect (`ListInstances`) | connect_metadata.yaml | connect_Hello |
| `ListInstances` | connect_metadata.yaml | connect_ListInstances |
| `DescribeContact` | connect_metadata.yaml | connect_DescribeContact |
| Retrieve Contact Lens analytics configuration | connect_metadata.yaml | connect_Scenario_DescribeContactContactLens |
