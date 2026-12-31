# Amazon Connect — Cases on Contact Specification

> **DRAFT** — This specification describes a code example scenario demonstrating the new **Cases on Contact** feature for Amazon Connect. The scenario shows how to retrieve contacts and inspect the newly available `Cases` field, which contains case IDs and reference numbers linked to a contact. This eliminates the need for separate lookups to the Cases service when agents or applications need to see which cases are associated with a given contact interaction.

> **Note:** Amazon Connect now refers to a portfolio of agentic solutions for business functions. The legacy product is now called Amazon Connect Customer, or simply Customer. The legacy name may be used interchangeably in documentation.

### Resources

- An active Amazon Connect instance with Amazon Connect Cases enabled.
- At least one contact that has been linked to one or more cases within the instance.
- Appropriate IAM permissions for calling the Connect API actions used in this example (`connect:DescribeContact`, `connect:SearchContacts`, `connect:ListInstances`).

### Relevant documentation

- [Amazon Connect API Reference](https://docs.aws.amazon.com/connect/latest/APIReference/Welcome.html)
- [DescribeContact API](https://docs.aws.amazon.com/connect/latest/APIReference/API_DescribeContact.html)
- [SearchContacts API](https://docs.aws.amazon.com/connect/latest/APIReference/API_SearchContacts.html)
- [ListInstances API](https://docs.aws.amazon.com/connect/latest/APIReference/API_ListInstances.html)
- [Amazon Connect Cases Overview](https://docs.aws.amazon.com/connect/latest/adminguide/cases.html)
- [Amazon Connect Administrator Guide](https://docs.aws.amazon.com/connect/latest/adminguide/what-is-amazon-connect.html)
- [Amazon Connect Service Quotas](https://docs.aws.amazon.com/connect/latest/adminguide/amazon-connect-service-limits.html)

### API Actions Used

- [ListInstances](https://docs.aws.amazon.com/connect/latest/APIReference/API_ListInstances.html) — Lists Amazon Connect instances in the account.
- [DescribeContact](https://docs.aws.amazon.com/connect/latest/APIReference/API_DescribeContact.html) — Retrieves detailed information about a specific contact, now including the new `Cases` field.
- [SearchContacts](https://docs.aws.amazon.com/connect/latest/APIReference/API_SearchContacts.html) — Searches contacts in an Amazon Connect instance using various filter criteria and a required time range.

---

## Hello Amazon Connect

The Hello example demonstrates the simplest possible interaction with the Amazon Connect service by calling the **ListInstances** action.

### Action: ListInstances

- **Purpose**: Verify connectivity to the Amazon Connect service and confirm that at least one instance is available.
- **Parameters**:
  - `MaxResults` (integer, optional) — The maximum number of instances to return. Valid range: 1–10.
  - `NextToken` (string, optional) — A pagination token for retrieving the next page of results.
- **Response**:
  - `InstanceSummaryList` — A list of instance summary objects, each containing:
    - `Id` — The instance identifier.
    - `Arn` — The Amazon Resource Name of the instance.
    - `IdentityManagementType` — How user identity is managed (e.g., SAML, CONNECT_MANAGED).
    - `InstanceAlias` — The alias of the instance.
    - `CreatedTime` — When the instance was created.
    - `ServiceRole` — The service-linked role ARN.
    - `InstanceStatus` — The state of the instance (ACTIVE, CREATION_IN_PROGRESS, CREATION_FAILED).
    - `InboundCallsEnabled` / `OutboundCallsEnabled` — Whether inbound/outbound calls are enabled.
  - `NextToken` — Pagination token if more results are available.
- **Expected outcome**: The response contains a list of Amazon Connect instances. Print the instance ID, alias, and status for each to confirm connectivity.
- **Errors**:
  - `InvalidRequestException` — The request is not valid.
  - `InternalServiceException` — Internal server error.

---

## Scenario

### Overview

This scenario demonstrates the **Cases on Contact** feature. Previously, determining which cases were associated with a contact required a separate call to the Amazon Connect Cases service. With this enhancement, the `Contact` object returned by **DescribeContact** now includes a `Cases` field — a list of case entries, each containing a `CaseId` (unique identifier) and a `CaseReferenceNumber` (human-readable reference). This streamlines workflows by providing case context directly within the contact response.

The scenario performs the following steps:

1. **Setup** — Identify an active Amazon Connect instance. If none exists, display a message and exit.
2. **Find a contact** — Use a `ContactId` supplied by the user. If none is supplied, use `SearchContacts` to find recent contacts within a specified time range.
3. **Describe a contact and inspect cases** — Use `DescribeContact` to retrieve full contact details and read the new `Cases` field. When searching, describe contacts one at a time until one has a non-empty `Cases` field.
4. **Display case information** — Iterate through the returned case entries, displaying each case ID and reference number.
5. **Cleanup** — No resource cleanup is required (read-only operations).

---

### Setup

1. **List instances**: Call `ListInstances` to retrieve available Amazon Connect instances. Follow `NextToken` until all pages are read.
2. **Handle no instances**: If the list is empty, or no instance has `InstanceStatus` of `ACTIVE`, display a message explaining that an active Amazon Connect instance is required (see Resources), and exit without calling any other action.
3. **Select an instance**: If exactly one instance is `ACTIVE`, use it automatically. If several are `ACTIVE`, list them by alias and ID and ask the user which one to use, because a `ContactId` is valid only in the instance that owns it. Confirm the chosen instance's `InstanceStatus` is `ACTIVE`.
4. **Prepare identifiers**: Store the `InstanceId` for use in subsequent API calls. Prompt the user for an optional `ContactId`. A contact that has a linked case is the best input for this scenario. If the user provides one, skip Step 1 and go to Step 2. If the user does not, continue with Step 1.

---

### Step 1: Search for Contacts

Use the **SearchContacts** action to find contacts within a recent time range. This demonstrates how to locate contacts programmatically before inspecting their case associations.

#### Action: SearchContacts

- **Purpose**: Search for contacts in the Amazon Connect instance to find contacts that may have associated cases.
- **Required Parameters**:
  - `InstanceId` (string) — The identifier of the Amazon Connect instance.
  - `TimeRange` (object) — The time range for the search:
    - `Type` (string) — The type of timestamp to search on. Valid values: `INITIATION_TIMESTAMP`, `SCHEDULED_TIMESTAMP`, `CONNECTED_TO_AGENT_TIMESTAMP`, `DISCONNECT_TIMESTAMP`.
    - `StartTime` (timestamp) — The start of the time range.
    - `EndTime` (timestamp) — The end of the time range.
- **Optional Parameters**:
  - `MaxResults` (integer) — Maximum number of results per page (1–100).
  - `NextToken` (string) — Pagination token.
  - `SearchCriteria` (object) — Additional search filters such as:
    - `Channels` — Filter by channel type (VOICE, CHAT, TASK, EMAIL).
    - `AgentIds` — Filter by specific agent identifiers.
    - `QueueIds` — Filter by queue identifiers.
    - `InitiationMethods` — Filter by how the contact was initiated.
    - `ContactAnalysis` — Filter by transcript content.
    - `SearchableContactAttributes` — Filter by custom contact attributes.
  - `Sort` (object) — Sorting options:
    - `FieldName` (string) — The field to sort by.
    - `Order` (string) — `ASCENDING` or `DESCENDING`.
- **Response**:
  - `Contacts` — A list of `ContactSearchSummary` objects containing summary information for each matching contact (Id, Arn, Channel, InitiationTimestamp, AgentInfo, QueueInfo, etc.).
  - `NextToken` — Pagination token if more results exist.
  - `TotalCount` — Total number of contacts matching the query.
- **Pagination**: If `NextToken` is present in the response, repeat the call with the token to retrieve subsequent pages of results.
- **Expected outcome**: A list of recent contacts is returned. The search results do not include case information, so there is no way to tell from this response which contacts have cases. Pass the contact IDs to Step 2, which checks them in order.
- **If no contacts are returned**: Display a message that no contacts were found in the time range and exit, suggesting the user widen the time range or supply a `ContactId`.

---

### Step 2: Describe a Contact and Inspect the Cases Field

Use the **DescribeContact** action to retrieve the full details of a specific contact, including the new `Cases` field.

- **If the user supplied a `ContactId`**: Describe that contact only. If the contact can't be read, display a message and end with a failure result. If the error is `AccessDeniedException`, the message says access to the contact was denied and names the `connect:DescribeContact` permission. For any other error, the message tells the user to check that the `ContactId` belongs to this instance and is less than 24 months old.
- **If contacts came from Step 1**: Describe the contacts in order, up to a small fixed limit (for example, 20), and stop at the first contact whose `Cases` field is non-empty. If a contact can't be described, display a message, skip it, and count it as unread. Count a contact as read only after `DescribeContact` succeeds. If no contact has cases, display a summary of how many contacts were read and how many were unread, and suggest supplying a `ContactId` of a contact that is linked to a case.
  - If at least one contact was read, the run succeeds. The summary reads "Read N contact(s); none have associated cases." If any contacts were unread, it adds "M contact(s) could not be read."
  - If no contact could be read, the summary says that M contact(s) could not be read, so no cases could be checked, and that the likely cause is missing permissions on `DescribeContact`. The run ends with a failure result. It must not say that the contacts have no cases.
- **Exit status**: A failure result makes the command-line entry point exit with a non-zero code, and the closing message is "Scenario ended without reading any contact." Otherwise it exits with 0. Finding no active instance, or no contacts in the time range, is not a failure.

#### Action: DescribeContact

- **Purpose**: Retrieve detailed information about a specific contact, including the newly available list of associated cases.
- **Required Parameters**:
  - `InstanceId` (string) — The identifier of the Amazon Connect instance.
  - `ContactId` (string) — The identifier of the contact to describe.
- **Response**:
  - `Contact` (object) — The full contact object, which includes (among many fields):
    - `Arn` — The Amazon Resource Name of the contact.
    - `Id` — The contact identifier.
    - `InitiationMethod` — How the contact was initiated (INBOUND, OUTBOUND, TRANSFER, etc.).
    - `Channel` — The channel of the contact (VOICE, CHAT, TASK, EMAIL).
    - `InitiationTimestamp` / `DisconnectTimestamp` — When the contact started and ended.
    - `AgentInfo` — Details about the assigned agent.
    - `QueueInfo` — Details about the queue.
    - `DisconnectReason` — Why the contact was disconnected.
    - **`Cases`** *(NEW)* — A list of case entries associated with this contact. Each entry contains:
      - `CaseId` (string) — The unique identifier for the case.
      - `CaseReferenceNumber` (string) — A human-readable reference number for the case.
    - Additional fields: `Name`, `Description`, `Tags`, `RoutingCriteria`, `SegmentAttributes`, `Recordings`, `CustomerEndpoint`, `SystemEndpoint`, etc.
- **Expected outcome**: The `Contact` object is returned. If the contact has associated cases, the `Cases` field contains one or more entries. If no cases are linked, the field is empty or absent.
- **Important notes**:
  - Contact information remains available in Amazon Connect for 24 months from the `InitiationTimestamp`, after which it is deleted.
  - `SystemEndpoint` is not populated for contacts with initiation method of MONITOR, QUEUE_TRANSFER, or CALLBACK.

---

### Step 3: Display Associated Case Information

After retrieving the contact, iterate through the `Cases` field and display the case details.

- **For each case entry** in `Contact.Cases`:
  - Display the `CaseId` — the unique identifier that can be used with the Amazon Connect Cases API for further case operations (e.g., `GetCase`).
  - Display the `CaseReferenceNumber` — the human-readable reference number that agents and customers can use to refer to the case.
- **If no cases are associated**: Display a message indicating that no cases are linked to this contact.
- **Expected outcome**: The user sees a clear list of case IDs and reference numbers associated with the contact, demonstrating the value of the Cases on Contact feature.

---

### Cleanup

No cleanup is required for this scenario. All operations are read-only and do not create, modify, or delete any resources.

---

### Outcome

After completing this scenario, the user will have:

1. **Verified connectivity** to Amazon Connect by listing instances.
2. **Searched for contacts** within a time range using `SearchContacts`.
3. **Retrieved detailed contact information** including the new `Cases` field using `DescribeContact`.
4. **Inspected case associations** directly from the contact response, demonstrating how the Cases on Contact feature eliminates the need for separate Cases API lookups.

This feature enables more efficient contact center workflows by providing agents and applications with immediate visibility into which cases are linked to each contact interaction.

---

## Errors

| Action | Exception | Handling |
|---|---|---|
| ListInstances | InvalidRequestException | Validate that the request parameters are well-formed before calling. Log the error message and prompt the user to check their AWS credentials and permissions. |
| ListInstances | InternalServiceException | Internal server error. Log the error and retry later. |
| DescribeContact | ResourceNotFoundException | The specified contact or instance was not found. Verify that the `InstanceId` and `ContactId` are correct and that the contact data has not expired (24-month retention window). |
| DescribeContact | AccessDeniedException | The caller isn't allowed to describe the contact. Don't report this as "no cases" or blame the `ContactId`. When a `ContactId` was supplied, display an access-denied message that names `connect:DescribeContact` and end with a failure result. When searching, count the contact as unread and continue. |
| DescribeContact | InvalidParameterException | One or more parameters are not valid. Verify the `InstanceId` and `ContactId` formats. |
| DescribeContact | InvalidRequestException | The request is not valid. Log the error message and check the request. |
| DescribeContact | InternalServiceException | Internal server error. Log the error and retry later. |
| DescribeContact | ThrottlingException | The request was throttled. Retry with backoff. |
| SearchContacts | InvalidParameterException | One or more parameters are not valid. Verify the `TimeRange` values are correct, `InstanceId` is valid, and search criteria conform to the expected format. |
| SearchContacts | InvalidRequestException | The request is not valid. Log the error message and check the request. |
| SearchContacts | ResourceNotFoundException | The specified instance was not found. Verify the `InstanceId`. |
| SearchContacts | InternalServiceException | Internal server error. Log the error and retry later. |
| SearchContacts | ThrottlingException | The request was throttled. Retry with backoff. |

---

## Metadata

| Action/Scenario | Metadata File | Metadata Key |
|---|---|---|
| Hello Amazon Connect | connect_metadata.yaml | connect_Hello |
| Cases on Contact Scenario | connect_metadata.yaml | connect_Scenario_CasesOnContact |
| ListInstances | connect_metadata.yaml | connect_ListInstances |
| DescribeContact | connect_metadata.yaml | connect_DescribeContact |
| SearchContacts | connect_metadata.yaml | connect_SearchContacts |
