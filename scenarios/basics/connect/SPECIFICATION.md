# Amazon Connect Contact Center Basics Specification

This specification describes a Basics scenario for Amazon Connect that programmatically provisions a fully functional cloud contact center from scratch. The scenario walks through creating an Amazon Connect instance, configuring its operational components (hours of operation, queues, contact flows, routing profiles), creating an agent user, and then tearing everything down. This demonstrates how developers can automate contact center provisioning using the Amazon Connect API, eliminating manual console configuration.

**DRAFT** — This specification is auto-generated and should be reviewed for accuracy before implementation.

### Resources

The scenario creates all AWS resources it needs. No pre-existing resources are required beyond valid AWS credentials with appropriate Amazon Connect permissions.

External (non-Connect) prerequisite resources: **None**. This scenario uses only the Amazon Connect service client. No CloudFormation stack is needed for setup.

### Relevant documentation

* [What is Amazon Connect?](https://docs.aws.amazon.com/connect/latest/adminguide/what-is-amazon-connect.html)
* [Amazon Connect API Reference](https://docs.aws.amazon.com/connect/latest/APIReference/Welcome.html)
* [Create an Amazon Connect instance](https://docs.aws.amazon.com/connect/latest/adminguide/amazon-connect-instances.html)
* [Amazon Connect Flow language](https://docs.aws.amazon.com/connect/latest/APIReference/flow-language.html)
* [Example flow in Amazon Connect Flow language](https://docs.aws.amazon.com/connect/latest/devguide/flow-language-example.html)
* [Security Profiles in Amazon Connect](https://docs.aws.amazon.com/connect/latest/adminguide/connect-security-profiles.html)
* [CreateInstance API](https://docs.aws.amazon.com/connect/latest/APIReference/API_CreateInstance.html)
* [DescribeInstance API](https://docs.aws.amazon.com/connect/latest/APIReference/API_DescribeInstance.html)
* [CreateHoursOfOperation API](https://docs.aws.amazon.com/connect/latest/APIReference/API_CreateHoursOfOperation.html)
* [CreateQueue API](https://docs.aws.amazon.com/connect/latest/APIReference/API_CreateQueue.html)
* [CreateContactFlow API](https://docs.aws.amazon.com/connect/latest/APIReference/API_CreateContactFlow.html)
* [CreateRoutingProfile API](https://docs.aws.amazon.com/connect/latest/APIReference/API_CreateRoutingProfile.html)
* [ListSecurityProfiles API](https://docs.aws.amazon.com/connect/latest/APIReference/API_ListSecurityProfiles.html)
* [CreateUser API](https://docs.aws.amazon.com/connect/latest/APIReference/API_CreateUser.html)
* [DeleteUser API](https://docs.aws.amazon.com/connect/latest/APIReference/API_DeleteUser.html)
* [DeleteInstance API](https://docs.aws.amazon.com/connect/latest/APIReference/API_DeleteInstance.html)

### API Actions Used

* [CreateInstance](https://docs.aws.amazon.com/connect/latest/APIReference/API_CreateInstance.html) — Initiates an Amazon Connect instance with all supported channels enabled.
* [DescribeInstance](https://docs.aws.amazon.com/connect/latest/APIReference/API_DescribeInstance.html) — Returns the current state of the specified instance; used to poll until the instance reaches ACTIVE status.
* [CreateHoursOfOperation](https://docs.aws.amazon.com/connect/latest/APIReference/API_CreateHoursOfOperation.html) — Creates hours of operation that define when the contact center is available.
* [CreateQueue](https://docs.aws.amazon.com/connect/latest/APIReference/API_CreateQueue.html) — Creates a new queue for routing contacts to agents.
* [CreateContactFlow](https://docs.aws.amazon.com/connect/latest/APIReference/API_CreateContactFlow.html) — Creates a contact flow (IVR) that defines the customer experience.
* [CreateRoutingProfile](https://docs.aws.amazon.com/connect/latest/APIReference/API_CreateRoutingProfile.html) — Creates a routing profile that links queues, channels, and priorities.
* [ListSecurityProfiles](https://docs.aws.amazon.com/connect/latest/APIReference/API_ListSecurityProfiles.html) — Lists available security profiles, used to find the built-in "Agent" security profile for user creation.
* [CreateUser](https://docs.aws.amazon.com/connect/latest/APIReference/API_CreateUser.html) — Creates an agent user account in the Connect instance.
* [DeleteUser](https://docs.aws.amazon.com/connect/latest/APIReference/API_DeleteUser.html) — Deletes the agent user account.
* [DeleteInstance](https://docs.aws.amazon.com/connect/latest/APIReference/API_DeleteInstance.html) — Deletes the Amazon Connect instance and all associated resources.

## Scenario

This scenario demonstrates how to programmatically build a complete Amazon Connect cloud contact center from the ground up. The workflow mirrors the real-world steps an infrastructure engineer would follow: provision the instance, configure business hours, create call queues and contact flows, set up routing, and onboard an agent. After verifying the configuration, the scenario tears everything down.

**Important**: Amazon Connect enforces a limit on the total number of instances that can be created or deleted within a 30-day period. Users should be aware of this throttle when running the scenario.

### Setup

No external prerequisites are required. The scenario is fully self-contained: it creates the Amazon Connect instance and all dependent resources using the Connect service API.

The wrapper class should accept an Amazon Connect client in its constructor.

### Step 1: Create an Amazon Connect Instance

**Action**: `CreateInstance`

Create a new Amazon Connect instance using `CONNECT_MANAGED` identity management (simplest approach — no external directory needed).

**Parameters**:
- `IdentityManagementType`: `"CONNECT_MANAGED"`
- `InstanceAlias`: A unique alias for the instance (e.g., `"sdk-example-<timestamp>"` to avoid collisions)
- `InboundCallsEnabled`: `True`
- `OutboundCallsEnabled`: `True`

**Response**: Returns the instance `Id` and `Arn`. Store the `Id` — it is used in every subsequent API call.

Print the instance ID and ARN to the user. Explain that the instance is being provisioned and will take a few minutes to become active.

```
Creating Amazon Connect instance with alias 'sdk-example-20241215-143000'...
Instance creation initiated.
  Instance ID: aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee
  Instance ARN: arn:aws:connect:us-east-1:123456789012:instance/aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee
```

### Step 2: Wait for the Instance to Become Active

**Action**: `DescribeInstance`

Poll the instance status until it transitions from `CREATION_IN_PROGRESS` to `ACTIVE`. Implement polling with exponential backoff (e.g., start at 10 seconds, increase up to 30 seconds, with a maximum total wait of 10 minutes).

**Parameters**:
- `InstanceId`: The instance ID from Step 1

**Response**: Check `Instance.InstanceStatus`. Valid values:
- `CREATION_IN_PROGRESS` — Keep polling
- `ACTIVE` — Proceed to next step
- `CREATION_FAILED` — Report the error from `Instance.StatusReason.Message` and abort

If the instance becomes `ACTIVE`, print the instance details including the access URL.

```
Waiting for instance to become active...
  Status: CREATION_IN_PROGRESS (waiting 10s)
  Status: CREATION_IN_PROGRESS (waiting 20s)
  Status: ACTIVE
Instance is now active!
  Access URL: https://sdk-example-20241215-143000.my.connect.aws
```

If the instance fails, print the reason and skip to cleanup.

```
ERROR: Instance creation failed. Reason: <StatusReason.Message>
Proceeding to cleanup...
```

### Step 3: Create Hours of Operation

**Action**: `CreateHoursOfOperation`

Create hours of operation that define when the contact center is open. Configure a simple 24/7 schedule (or a Monday–Friday 9 AM – 5 PM schedule) using the America/New_York timezone.

**Parameters**:
- `InstanceId`: The instance ID from Step 1
- `Name`: `"Example Hours"`
- `Description`: `"Hours of operation created by SDK example"`
- `TimeZone`: `"America/New_York"`
- `Config`: An array of `HoursOfOperationConfig` objects — one entry per day:
  - `Day`: `"MONDAY"` through `"FRIDAY"` (or all 7 days for 24/7)
  - `StartTime`: `{"Hours": 0, "Minutes": 0}` (for 24/7) or `{"Hours": 9, "Minutes": 0}` (for business hours)
  - `EndTime`: `{"Hours": 23, "Minutes": 59}` (for 24/7) or `{"Hours": 17, "Minutes": 0}` (for business hours)

**Response**: Returns `HoursOfOperationId` and `HoursOfOperationArn`. Store the `HoursOfOperationId` — needed for queue creation.

```
Creating hours of operation 'Example Hours' (Mon-Fri, 9 AM - 5 PM ET)...
  Hours of Operation ID: hhhhhhhh-hhhh-hhhh-hhhh-hhhhhhhhhhhh
```

### Step 4: Create a Queue

**Action**: `CreateQueue`

Create a contact queue that holds incoming contacts until they can be routed to an available agent.

**Parameters**:
- `InstanceId`: The instance ID from Step 1
- `Name`: `"Example Queue"`
- `Description`: `"Queue created by SDK example"`
- `HoursOfOperationId`: The hours of operation ID from Step 3

**Response**: Returns `QueueId` and `QueueArn`. Store the `QueueId` — needed for routing profile creation.

```
Creating queue 'Example Queue'...
  Queue ID: qqqqqqqq-qqqq-qqqq-qqqq-qqqqqqqqqqqq
```

### Step 5: Create a Contact Flow

**Action**: `CreateContactFlow`

Create a simple inbound contact flow using the Amazon Connect Flow Language (JSON). The flow plays a welcome message and then disconnects. This is a minimal flow suitable for demonstration.

**Parameters**:
- `InstanceId`: The instance ID from Step 1
- `Name`: `"Example Contact Flow"`
- `Description`: `"Contact flow created by SDK example"`
- `Type`: `"CONTACT_FLOW"`
- `Status`: `"PUBLISHED"`
- `Content`: A JSON string representing a simple flow with two actions:
  1. A `MessageParticipant` action that plays a text prompt (e.g., "Thank you for calling. This is a sample contact flow created by the AWS SDK.")
  2. A `DisconnectParticipant` action that ends the contact

The flow JSON structure follows the Amazon Connect Flow Language specification:
```json
{
  "Version": "2019-10-30",
  "StartAction": "<uuid-for-message-action>",
  "Actions": [
    {
      "Identifier": "<uuid-for-message-action>",
      "Type": "MessageParticipant",
      "Transitions": {
        "NextAction": "<uuid-for-disconnect-action>",
        "Errors": [],
        "Conditions": []
      },
      "Parameters": {
        "Text": "Thank you for calling. This is a sample contact flow created by the AWS SDK."
      }
    },
    {
      "Identifier": "<uuid-for-disconnect-action>",
      "Type": "DisconnectParticipant",
      "Transitions": {},
      "Parameters": {}
    }
  ]
}
```

**Response**: Returns `ContactFlowId` and `ContactFlowArn`. Store the `ContactFlowId`.

```
Creating contact flow 'Example Contact Flow'...
  Contact Flow ID: ffffffff-ffff-ffff-ffff-ffffffffffff
```

### Step 6: Create a Routing Profile

**Action**: `CreateRoutingProfile`

Create a routing profile that links the queue, defines channel concurrencies, and determines how contacts are assigned to agents.

**Parameters**:
- `InstanceId`: The instance ID from Step 1
- `Name`: `"Example Routing Profile"`
- `Description`: `"Routing profile created by SDK example"`
- `DefaultOutboundQueueId`: The queue ID from Step 4
- `MediaConcurrencies`: An array with at least one entry:
  - `Channel`: `"VOICE"`
  - `Concurrency`: `1`
  - `CrossChannelBehavior`: `{"BehaviorType": "ROUTE_CURRENT_CHANNEL_ONLY"}`
- `QueueConfigs`: An array with one entry linking the queue:
  - `QueueReference`: `{"QueueId": "<queue-id>", "Channel": "VOICE"}`
  - `Priority`: `1`
  - `Delay`: `0`

**Response**: Returns `RoutingProfileId` and `RoutingProfileArn`. Store the `RoutingProfileId` — needed for user creation.

```
Creating routing profile 'Example Routing Profile'...
  Routing Profile ID: rrrrrrrr-rrrr-rrrr-rrrr-rrrrrrrrrrrr
```

### Step 7: List Security Profiles

**Action**: `ListSecurityProfiles`

List the security profiles available in the instance to find the built-in "Agent" security profile. Every Connect instance comes with pre-configured security profiles (Admin, Agent, CallCenterManager, QualityAnalyst). The "Agent" profile is used when creating a standard agent user.

**Parameters**:
- `InstanceId`: The instance ID from Step 1

**Response**: Returns `SecurityProfileSummaryList` — an array of objects each containing `Id`, `Arn`, and `Name`. Iterate through the list to find the entry where `Name` equals `"Agent"`. Store the `Id` of the "Agent" security profile.

Handle pagination if `NextToken` is present in the response.

```
Listing security profiles...
  Found 4 security profiles:
    - Admin (ID: spspspsp-spsp-spsp-spsp-spspspspspsp)
    - Agent (ID: agagagag-agag-agag-agag-agagagagagag)  <-- Using this
    - CallCenterManager (ID: cccccccc-cccc-cccc-cccc-cccccccccccc)
    - QualityAnalyst (ID: qaqaqaqa-qaqa-qaqa-qaqa-qaqaqaqaqaqa)
```

### Step 8: Create an Agent User

**Action**: `CreateUser`

Create an agent user in the Amazon Connect instance. The user is configured with the routing profile from Step 6 and the "Agent" security profile from Step 7. Since the instance uses `CONNECT_MANAGED` identity, a password must be provided.

**Parameters**:
- `InstanceId`: The instance ID from Step 1
- `Username`: `"example-agent"` (up to 20 characters)
- `Password`: A generated password meeting Connect requirements (must contain uppercase, lowercase, number, and special character, e.g., `"ExAmPlE!1234"`)
- `IdentityInfo`:
  - `FirstName`: `"Example"`
  - `LastName`: `"Agent"`
- `PhoneConfig`:
  - `PhoneType`: `"SOFT_PHONE"`
  - `AutoAccept`: `False`
  - `AfterContactWorkTimeLimit`: `10`
- `SecurityProfileIds`: `["<agent-security-profile-id>"]` (from Step 7)
- `RoutingProfileId`: The routing profile ID from Step 6

**Response**: Returns `UserId` and `UserArn`. Store the `UserId` — needed for cleanup.

```
Creating agent user 'example-agent'...
  User ID: uuuuuuuu-uuuu-uuuu-uuuu-uuuuuuuuuuuu
  User ARN: arn:aws:connect:us-east-1:123456789012:instance/.../agent/uuuuuuuu-uuuu-uuuu-uuuu-uuuuuuuuuuuu

Contact center setup is complete! The instance has:
  - Hours of operation (Mon-Fri, 9 AM - 5 PM ET)
  - A contact queue
  - A published contact flow
  - A routing profile linking the queue to voice channel
  - An agent user ready to handle calls
```

### Cleanup

The cleanup section tears down all resources created during the scenario. It runs in a `try/finally` block to ensure cleanup occurs even if the scenario fails partway through.

**Important ordering**: Delete resources in reverse dependency order. The user must be deleted before the instance, because `DeleteInstance` deletes all associated resources. However, explicitly deleting the user first demonstrates both the `DeleteUser` API and proper resource lifecycle management.

#### Step 9: Delete the Agent User

**Action**: `DeleteUser`

Delete the agent user created in Step 8. This should be attempted even if user creation partially failed.

**Parameters**:
- `InstanceId`: The instance ID from Step 1
- `UserId`: The user ID from Step 8

**Response**: Returns an empty response on success.

Handle `ResourceNotFoundException` gracefully — the user may already have been deleted or may not have been created.

```
Deleting agent user 'example-agent'...
  User deleted successfully.
```

#### Step 10: Delete the Amazon Connect Instance

**Action**: `DeleteInstance`

Delete the Amazon Connect instance. This also deletes all resources associated with the instance (queues, contact flows, hours of operation, routing profiles, etc.).

**Note**: Amazon Connect enforces a limit on the total number of instances that you can create or delete in 30 days.

**Parameters**:
- `InstanceId`: The instance ID from Step 1

**Response**: Returns an empty response on success.

Handle `ResourceNotFoundException` gracefully — the instance may already have been deleted.

```
Deleting Amazon Connect instance...
  Instance deleted successfully.

Amazon Connect Basics scenario complete.
```

### Outcome

After running the scenario, the user will have learned how to:

1. **Provision** an Amazon Connect instance programmatically and wait for it to become active.
2. **Configure** hours of operation to define when the contact center is open.
3. **Create** a queue where incoming contacts wait for available agents.
4. **Define** a contact flow using the Amazon Connect Flow Language to control the customer experience.
5. **Set up** a routing profile that links queues, channels, and agent concurrency.
6. **Discover** the built-in security profiles available in a Connect instance.
7. **Create** an agent user with proper routing and security configurations.
8. **Clean up** by deleting users and the instance to avoid orphaned resources.

All resources created during the scenario are deleted during cleanup. The `DeleteInstance` call ensures no orphaned resources remain.

## Errors

| Action | Exception | Handling |
|-|-|-|
| `CreateInstance` | `InvalidRequestException` | Notify the user the request parameters are invalid (e.g., duplicate alias). Suggest a unique instance alias and retry. |
| `DescribeInstance` | `ResourceNotFoundException` | The instance does not exist. Report the error and skip to cleanup. |
| `CreateHoursOfOperation` | `DuplicateResourceException` | A resource with the same name already exists. Notify the user and suggest a different name. |
| `CreateQueue` | `InvalidParameterException` | One or more parameters are invalid. Validate the HoursOfOperationId and notify the user. |
| `CreateContactFlow` | `InvalidContactFlowException` | The contact flow JSON is invalid. Log the validation problems and notify the user. |
| `CreateRoutingProfile` | `DuplicateResourceException` | A routing profile with the same name already exists. Notify the user and suggest a different name. |
| `ListSecurityProfiles` | `ResourceNotFoundException` | The instance was not found. Report the error and skip to cleanup. |
| `CreateUser` | `LimitExceededException` | The user limit for the instance has been reached. Notify the user and skip user creation. |
| `DeleteUser` | `ResourceNotFoundException` | The user was already deleted or never created. Log a warning and continue cleanup. |
| `DeleteInstance` | `ResourceNotFoundException` | The instance was already deleted or never created. Log a warning and continue. |

## Metadata

| action / scenario | metadata file | metadata key |
|-|-|-|
| `CreateInstance` | connect_metadata.yaml | connect_CreateInstance |
| `DescribeInstance` | connect_metadata.yaml | connect_DescribeInstance |
| `CreateHoursOfOperation` | connect_metadata.yaml | connect_CreateHoursOfOperation |
| `CreateQueue` | connect_metadata.yaml | connect_CreateQueue |
| `CreateContactFlow` | connect_metadata.yaml | connect_CreateContactFlow |
| `CreateRoutingProfile` | connect_metadata.yaml | connect_CreateRoutingProfile |
| `ListSecurityProfiles` | connect_metadata.yaml | connect_ListSecurityProfiles |
| `CreateUser` | connect_metadata.yaml | connect_CreateUser |
| `DeleteUser` | connect_metadata.yaml | connect_DeleteUser |
| `DeleteInstance` | connect_metadata.yaml | connect_DeleteInstance |
| `Amazon Connect Basics Scenario` | connect_metadata.yaml | connect_Scenario |
