# Amazon Connect (AWS Lily) — DescribeContact API Contact Lens Section Specification

> **DRAFT** — This specification describes a new feature demonstration for Amazon Connect showing how the DescribeContact API now returns Contact Lens conversational analytics configuration. This new capability enables customers to programmatically retrieve a contact's analytics settings—including language, redaction, sentiment analysis, summarization, and rules configuration—directly from the DescribeContact API response, consistent with what is already available in contact trace records (CTRs) and contact events.

## Purpose

This example demonstrates the new Contact Lens section in the DescribeContact API response. Previously, customers could only access Contact Lens conversational analytics configuration through contact trace records or contact events. With this enhancement, the same configuration is now available directly in the DescribeContact API, providing a unified and convenient way to retrieve a contact's analytics settings programmatically.

**Customer value**: Contact center developers and operations teams can now use a single API call to retrieve both core contact metadata and the full Contact Lens analytics configuration. This eliminates the need to correlate data across CTRs and contact events to determine how a contact was configured for analytics, redaction, sentiment, and summarization.

### Resources

- An existing Amazon Connect instance with Contact Lens enabled
- At least one completed contact with Contact Lens conversational analytics configured (via the "Set recording and analytics behavior" contact flow block)
- Appropriate IAM permissions to call the Amazon Connect DescribeContact API
- Use a cloud formation template for setup if possible. If a stack is created, clean it up after the scenario. 

### Relevant documentation

- [Amazon Connect API Reference — DescribeContact](https://docs.aws.amazon.com/connect/latest/APIReference/API_DescribeContact.html)
- [Amazon Connect API Reference — AnalyticsConfiguration](https://docs.aws.amazon.com/connect/latest/APIReference/API_AnalyticsConfiguration.html)
- [Amazon Connect API Reference — RedactionConfiguration](https://docs.aws.amazon.com/connect/latest/APIReference/API_RedactionConfiguration.html)
- [Amazon Connect API Reference — SummaryConfiguration](https://docs.aws.amazon.com/connect/latest/APIReference/API_SummaryConfiguration.html)
- [Amazon Connect Contact Trace Record Data Model](https://docs.aws.amazon.com/connect/latest/adminguide/ctr-data-model.html)
- [Contact Lens for Amazon Connect — Set recording and analytics behavior](https://docs.aws.amazon.com/connect/latest/adminguide/set-recording-behavior.html)
- [Amazon Connect Release Notes — Contact Lens in DescribeContact](https://docs.aws.amazon.com/connect/latest/adminguide/amazon-connect-release-notes.html)

### API Actions Used

- [DescribeContact](https://docs.aws.amazon.com/connect/latest/APIReference/API_DescribeContact.html) — Retrieves details of a specified contact, now including the Contact Lens conversational analytics configuration.

## Scenario

This scenario demonstrates how to use the DescribeContact API to retrieve the Contact Lens conversational analytics configuration for a completed contact. The example walks through calling the API, extracting the new `AnalyticsConfiguration` section from the response, and inspecting each sub-configuration (language, redaction, sentiment, summarization, and rules).

### Setup

1. **Identify prerequisites**: Ensure the Amazon Connect instance has Contact Lens enabled at the instance level (via the Analytics Tools settings page). Use a stack if possible to create what is needed. If it cannot be found or created, exit gracefully.
2. **Obtain identifiers**: Collect the `InstanceId` (the Amazon Connect instance identifier) and a `ContactId` for a completed contact that had Contact Lens analytics enabled during the interaction.
   - The `InstanceId` can be found in the Amazon Resource Name (ARN) of the instance.
   - The `ContactId` can be obtained from contact search, contact event streams, or contact trace records.
3. **Verify Contact Lens was enabled**: The target contact must have been processed through a contact flow that included the "Set recording and analytics behavior" block with Contact Lens analytics enabled. Without this, the `AnalyticsConfiguration` section will not be present in the response.
4. **Clean up** prompt the user and clean up everything that was created.

### Step 1: Call DescribeContact to retrieve contact details with Contact Lens configuration

Call the `DescribeContact` API with the following required parameters:

**Request Parameters:**

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `InstanceId` | String | Yes | The identifier of the Amazon Connect instance. Min length: 1, Max length: 100. |
| `ContactId` | String | Yes | The identifier of the contact. Min length: 1, Max length: 256. |

**Request format:**
```
GET /contacts/{InstanceId}/{ContactId}
```

The API returns a `Contact` object containing comprehensive contact information. With this new feature, the response now includes an `AnalyticsConfiguration` object within the contact data.

### Step 2: Extract and inspect the AnalyticsConfiguration from the response

The `AnalyticsConfiguration` object within the `Contact` response contains the following sub-configurations:

**AnalyticsConfiguration structure:**

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `LanguageConfiguration` | LanguageConfiguration object | Yes | The language configuration for conversational analytics. |
| `RedactionConfiguration` | RedactionConfiguration object | Yes | The redaction configuration for conversational analytics. |
| `SentimentConfiguration` | SentimentConfiguration object | Yes | The sentiment configuration for conversational analytics. |
| `SummaryConfiguration` | SummaryConfiguration object | Yes | The summary configuration for conversational analytics. |
| `RulesConfiguration` | RulesConfiguration object | Yes | The rules configuration for conversational analytics. |

### Step 3: Inspect the LanguageConfiguration

The `LanguageConfiguration` object contains:

| Field | Type | Description |
|-------|------|-------------|
| `LanguageLocale` | String | The language locale used by conversational analytics to analyze the contact (e.g., `en-US`, `es-US`, `fr-FR`). |

Verify that the language locale matches the expected language configured in the contact flow's "Set recording and analytics behavior" block.

### Step 4: Inspect the RedactionConfiguration

The `RedactionConfiguration` object contains:

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `Behavior` | String | Yes | Whether redaction is enabled or disabled. Valid values: `Enable`, `Disable`. |
| `Policy` | String | Yes | The redaction output policy. Valid values: `None`, `RedactedOnly`, `RedactedAndOriginal`. |
| `Entities` | Array of Strings | No | The list of PII entity types to redact (e.g., `NAME`, `ADDRESS`, `CREDIT_DEBIT_NUMBER`). |
| `MaskMode` | String | No | How redacted content is replaced. Valid values: `PII` (replaces with `[PII]`), `EntityType` (replaces with entity type name, e.g., `[NAME]`). |

Verify that the redaction settings align with the organization's data protection policies. For example, confirm that sensitive entity types such as `CREDIT_DEBIT_NUMBER` are included in the redaction entities list when PCI compliance is required.

### Step 5: Inspect the SentimentConfiguration

The `SentimentConfiguration` object contains:

| Field | Type | Description |
|-------|------|-------------|
| `Behavior` | String | Whether sentiment analysis is enabled or disabled. Valid values: `Enable`, `Disable`. Default: `Enable`. |

Verify that sentiment analysis is enabled for contacts where real-time supervisor alerts or post-call sentiment trending is desired.

### Step 6: Inspect the SummaryConfiguration

The `SummaryConfiguration` object contains:

| Field | Type | Description |
|-------|------|-------------|
| `SummaryModes` | Array of Strings | The summary modes that determine what type of summarization is generated. Valid values: `PostContact`, `AutomatedInteraction`, `ContactChain`. |

Verify that the expected summary modes are active. For example, `PostContact` enables generative AI-powered post-contact summaries, while `AutomatedInteraction` summarizes automated (bot) portions of the interaction.

### Step 7: Inspect the RulesConfiguration

The `RulesConfiguration` object contains:

| Field | Type | Description |
|-------|------|-------------|
| `Behavior` | String | Whether Contact Lens rules evaluation is enabled or disabled. Valid values: `Enable`, `Disable`. |

Verify that rules evaluation is enabled if the contact center relies on automatic categorization, alerts, or task creation based on Contact Lens rules.

### Step 8: Display or log the complete analytics configuration

Assemble and display the full Contact Lens analytics configuration for the contact. This provides a complete picture of how the contact was configured for conversational analytics, useful for:

- **Auditing**: Confirming that contacts are being processed with the correct analytics settings.
- **Troubleshooting**: Diagnosing why certain analytics features (e.g., summaries, sentiment) may not be available for a specific contact.
- **Compliance reporting**: Verifying that redaction settings meet organizational data protection requirements.
- **Operational monitoring**: Programmatically checking analytics configuration across contacts at scale.

### Cleanup

No cleanup is required for this read-only demonstration. The DescribeContact API is a GET operation that does not modify any resources.

### Outcome

After completing this scenario, the user will have:

1. Successfully called the DescribeContact API and retrieved the new Contact Lens `AnalyticsConfiguration` section from the response.
2. Inspected each sub-configuration: language locale, redaction settings, sentiment analysis, summarization modes, and rules configuration.
3. Understood how to programmatically verify that a contact's analytics configuration matches expected settings.
4. Learned how this new capability replaces the need to correlate data from contact trace records and contact events to determine analytics configuration.

The expected response includes the `AnalyticsConfiguration` nested within the `Contact` object, alongside existing fields such as `AgentInfo`, `QueueInfo`, `Channel`, `Recordings`, `DisconnectDetails`, and other standard contact attributes.

## Errors

| Action | Exception | Handling |
|--------|-----------|----------|
| `DescribeContact` | `ResourceNotFoundException` | Handle the case where the specified `ContactId` or `InstanceId` does not exist. Verify that the contact ID is valid, the contact has not expired (contacts are retained for 24 months from initiation), and the instance ID is correct. Display a clear message indicating the resource was not found. |

## Metadata

| Action/Scenario | Metadata File | Metadata Key |
|-----------------|---------------|--------------|
| `DescribeContact` | connect_metadata.yaml | connect_DescribeContact |
| Amazon Connect DescribeContact ContactLens Scenario | connect_metadata.yaml | connect_DescribeContactContactLens |
