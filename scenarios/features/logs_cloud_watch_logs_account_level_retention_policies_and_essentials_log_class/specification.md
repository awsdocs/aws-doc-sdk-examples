# Amazon CloudWatch Logs: Account-Level Retention Policies and Essentials Log Class Specification

This is a DRAFT specification for a code example scenario demonstrating Amazon CloudWatch Logs account-level retention policies with dry run preview and the Essentials log group class. The scenario showcases how administrators can manage log retention at scale across an entire AWS account, preview policy impact before applying changes, and leverage the cost-effective Essentials log class for infrequently accessed logs. These features simplify log management by eliminating the need to configure retention on each individual log group and by providing a lower-cost ingestion option for logs that do not require real-time monitoring.

### Resources

- No additional AWS resources beyond CloudWatch Logs are required for this scenario.
- An AWS account with appropriate IAM permissions for CloudWatch Logs operations is needed.
- Required permissions include: `logs:PutAccountPolicy`, `logs:DescribeAccountPolicies`, `logs:DeleteAccountPolicy`, `logs:PutRetentionPolicy`, `logs:DeleteRetentionPolicy`, `logs:CreateLogGroup`, `logs:DeleteLogGroup`, `logs:DescribeLogGroups`, `logs:PutLogEvents`, and `logs:CreateLogStream`.

### Relevant documentation

- [What is Amazon CloudWatch Logs?](https://docs.aws.amazon.com/AmazonCloudWatch/latest/logs/WhatIsCloudWatchLogs.html)
- [Amazon CloudWatch Logs concepts](https://docs.aws.amazon.com/AmazonCloudWatch/latest/logs/CloudWatchLogsConcepts.html)
- [Log classes](https://docs.aws.amazon.com/AmazonCloudWatch/latest/logs/CloudWatch_Logs_Log_Classes.html)
- [Working with log groups and log streams](https://docs.aws.amazon.com/AmazonCloudWatch/latest/logs/Working-with-log-groups-and-streams.html)
- [PutAccountPolicy API Reference](https://docs.aws.amazon.com/AmazonCloudWatchLogs/latest/APIReference/API_PutAccountPolicy.html)
- [DescribeAccountPolicies API Reference](https://docs.aws.amazon.com/AmazonCloudWatchLogs/latest/APIReference/API_DescribeAccountPolicies.html)
- [DeleteAccountPolicy API Reference](https://docs.aws.amazon.com/AmazonCloudWatchLogs/latest/APIReference/API_DeleteAccountPolicy.html)
- [CreateLogGroup API Reference](https://docs.aws.amazon.com/AmazonCloudWatchLogs/latest/APIReference/API_CreateLogGroup.html)
- [DescribeLogGroups API Reference](https://docs.aws.amazon.com/AmazonCloudWatchLogs/latest/APIReference/API_DescribeLogGroups.html)
- [PutRetentionPolicy API Reference](https://docs.aws.amazon.com/AmazonCloudWatchLogs/latest/APIReference/API_PutRetentionPolicy.html)
- [DeleteLogGroup API Reference](https://docs.aws.amazon.com/AmazonCloudWatchLogs/latest/APIReference/API_DeleteLogGroup.html)
- [DryRunResult data type](https://docs.aws.amazon.com/AmazonCloudWatchLogs/latest/APIReference/API_DryRunResult.html)

### API Actions Used

- [CreateLogGroup](https://docs.aws.amazon.com/AmazonCloudWatchLogs/latest/APIReference/API_CreateLogGroup.html) — Creates a log group with the specified name and optional log group class.
- [DescribeLogGroups](https://docs.aws.amazon.com/AmazonCloudWatchLogs/latest/APIReference/API_DescribeLogGroups.html) — Returns information about log groups, including retention settings, log class, and whether retention was set by an account policy.
- [PutRetentionPolicy](https://docs.aws.amazon.com/AmazonCloudWatchLogs/latest/APIReference/API_PutRetentionPolicy.html) — Sets the retention period for a specific log group.
- [PutAccountPolicy](https://docs.aws.amazon.com/AmazonCloudWatchLogs/latest/APIReference/API_PutAccountPolicy.html) — Creates an account-level policy (including RETENTION_POLICY type) that applies to all or a subset of log groups. Supports dry run preview.
- [DescribeAccountPolicies](https://docs.aws.amazon.com/AmazonCloudWatchLogs/latest/APIReference/API_DescribeAccountPolicies.html) — Returns a list of account policies filtered by policy type.
- [DeleteAccountPolicy](https://docs.aws.amazon.com/AmazonCloudWatchLogs/latest/APIReference/API_DeleteAccountPolicy.html) — Deletes an account-level policy. Supports dry run preview for retention policies.
- [DeleteLogGroup](https://docs.aws.amazon.com/AmazonCloudWatchLogs/latest/APIReference/API_DeleteLogGroup.html) — Deletes the specified log group and permanently deletes all archived log events.
- [PutLogEvents](https://docs.aws.amazon.com/AmazonCloudWatchLogs/latest/APIReference/API_PutLogEvents.html) — Uploads a batch of log events to a specified log stream.
- [CreateLogStream](https://docs.aws.amazon.com/AmazonCloudWatchLogs/latest/APIReference/API_CreateLogStream.html) — Creates a log stream within a specified log group.

---

## Hello CloudWatch Logs

### Hello CloudWatch Logs action

Verify connectivity to the CloudWatch Logs service by calling `DescribeLogGroups` with a limit of 1.

- Call `DescribeLogGroups` with `limit` set to `1`.
- If the call succeeds, print the name of the returned log group (if any) or a message confirming the service is reachable.
- If the call fails, print the error message.

**Parameters:**

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `limit` | Integer | No | The maximum number of items returned. Set to `1` for a simple connectivity check. Valid range: 1-50. |

---

## Scenario

### Scenario: Managing Account-Level Retention Policies and the Essentials Log Class

This scenario walks through the lifecycle of CloudWatch Logs account-level retention policies and demonstrates the Essentials log group class. The user will:

1. Create log groups using both the Standard and Essentials log classes.
2. Set an individual log-group-level retention policy.
3. Use dry run to preview the impact of an account-level retention policy before applying it.
4. Apply an account-level retention policy and observe its effect.
5. Verify the policy and inspect log group details to confirm the retention settings.
6. Delete the account-level retention policy with a dry run preview.
7. Clean up all created resources.

---

### Setup

1. **Create a Standard log group for application logs:**
   - Call `CreateLogGroup` with `logGroupName` set to a test name (e.g., `sdk-example-standard-logs`) and `logGroupClass` set to `STANDARD`.
   - This log group represents a production application that requires full CloudWatch Logs features.

   **Parameters:**

   | Parameter | Type | Required | Description |
   |-----------|------|----------|-------------|
   | `logGroupName` | String | Yes | The name of the log group. Length: 1-512 characters. Pattern: `[.\-_/#A-Za-z0-9]+`. |
   | `logGroupClass` | String | No | The class of the log group. Valid values: `STANDARD`, `INFREQUENT_ACCESS`, `DELIVERY`. Defaults to `STANDARD`. Cannot be changed after creation. |

2. **Create an Essentials log group for archival/audit logs:**
   - Call `CreateLogGroup` with `logGroupName` set to a test name (e.g., `sdk-example-essentials-logs`) and `logGroupClass` set to `ESSENTIALS` (or `INFREQUENT_ACCESS`; both values are accepted).
   - The Essentials log class provides lower ingestion costs and is ideal for logs that are accessed infrequently, such as audit trails or compliance logs.
   - Note: After a log group is created, its log class cannot be changed.

   **Essentials log class capabilities:**
   - Managed log ingestion and storage
   - Cross-account features
   - AWS KMS encryption
   - CloudWatch Logs Insights queries (most commands)
   - Export to Amazon S3
   - Sensitive data protection with masking
   - Does NOT support: Live Tail, metric filters, subscription filters, field indexing, anomaly detection, embedded metrics format, or GetLogEvents/FilterLogEvents API operations

3. **Create a log stream and put sample log events:**
   - Call `CreateLogStream` with the Standard log group name and a stream name (e.g., `sdk-example-stream`).
   - Call `PutLogEvents` to write a few sample log events to the stream, so the log group has stored data for dry run impact analysis.

4. **Set a log-group-level retention policy on the Standard log group:**
   - Call `PutRetentionPolicy` with `logGroupName` set to the Standard log group and `retentionInDays` set to `365`.
   - This establishes an individual retention policy to demonstrate how account-level policies interact with log-group-level policies.

   **Parameters:**

   | Parameter | Type | Required | Description |
   |-----------|------|----------|-------------|
   | `logGroupName` | String | Yes | The name of the log group. |
   | `retentionInDays` | Integer | Yes | Number of days to retain log events. Valid values: 1, 3, 5, 7, 14, 30, 60, 90, 120, 150, 180, 365, 400, 545, 731, 1096, 1827, 2192, 2557, 2922, 3288, 3653. |

5. **Verify the log groups were created with the correct settings:**
   - Call `DescribeLogGroups` with `logGroupNamePrefix` set to the common test prefix (e.g., `sdk-example-`).
   - Confirm both log groups exist, verify the `logGroupClass` field shows `STANDARD` and `ESSENTIALS` respectively, and confirm the Standard log group has a `retentionInDays` of `365`.

---

### Step 1: Preview account-level retention policy with dry run

Before creating an account-level retention policy, use the dry run feature to understand its impact on existing log groups.

- Call `PutAccountPolicy` with the following parameters:
  - `policyName`: A descriptive name (e.g., `sdk-example-retention-policy`)
  - `policyType`: `RETENTION_POLICY`
  - `policyDocument`: A JSON string specifying the retention configuration, e.g., `{"retentionInDays": 90, "enforcementMode": "RETROACTIVE"}`
  - `selectionCriteria`: `LogGroupNamePrefix="sdk-example-"` (to scope the policy to test log groups only)
  - `dryRun`: `true`

- The dry run does NOT create the policy. Instead, it returns a `dryRunResult` object containing:

  **DryRunResult fields:**

  | Field | Type | Description |
  |-------|------|-------------|
  | `totalMatchedLogGroups` | Integer | Number of log groups in scope that were analyzed. |
  | `increasedRetentionLogGroupCount` | Integer | Number of log groups whose retention would become longer. |
  | `decreasedRetentionLogGroupCount` | Integer | Number of log groups whose retention would become shorter. |
  | `unchangedRetentionLogGroupCount` | Integer | Number of log groups whose retention would not change. |
  | `failedAnalysisCount` | Integer | Number of log groups that could not be analyzed. |
  | `topLogGroupsImpacted` | Array of LogGroupImpact | Up to 20 log groups sorted by stored bytes, showing current and proposed retention. |

- Print the dry run results showing how many log groups would be affected, including the specific impact on each log group (current retention vs. proposed retention).
- Note: The `enforcementMode` in the policy document can be `RETROACTIVE` (applies to existing and new log groups) or `PROSPECTIVE` (applies only to newly created log groups). In this scenario, `RETROACTIVE` is used to demonstrate the full impact.
- Note: Only one dry run can be in progress for an account at a time. Log groups in the Delivery class are not included in the analysis.

**PutAccountPolicy Parameters:**

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `policyName` | String | Yes | Name for the policy. Must be unique within the account and cannot start with `aws/`. |
| `policyDocument` | String | Yes | Policy configuration as a JSON string. For retention policies: `{"retentionInDays": <days>, "enforcementMode": "<RETROACTIVE\|PROSPECTIVE>"}`. |
| `policyType` | String | Yes | The type of policy. Valid values: `DATA_PROTECTION_POLICY`, `SUBSCRIPTION_FILTER_POLICY`, `FIELD_INDEX_POLICY`, `TRANSFORMER_POLICY`, `METRIC_EXTRACTION_POLICY`, `RETENTION_POLICY`. |
| `scope` | String | No | Currently only valid value is `ALL`. Defaults to `ALL`. |
| `selectionCriteria` | String | No | Limits the policy to a subset of log groups. For retention policies, use `LogGroupNamePrefix="<prefix>"`. Max 25KB. |
| `dryRun` | Boolean | No | When `true`, previews impact without creating/updating the policy. Valid only for `RETENTION_POLICY`. Default: `false`. |

---

### Step 2: Create the account-level retention policy

After reviewing the dry run results, apply the policy.

- Call `PutAccountPolicy` with the same parameters as the dry run, but with `dryRun` set to `false` (or omitted, as the default is `false`).
  - `policyName`: `sdk-example-retention-policy`
  - `policyType`: `RETENTION_POLICY`
  - `policyDocument`: `{"retentionInDays": 90, "enforcementMode": "RETROACTIVE"}`
  - `selectionCriteria`: `LogGroupNamePrefix="sdk-example-"`

- The response contains an `accountPolicy` object with the created policy details:

  **AccountPolicy response fields:**

  | Field | Type | Description |
  |-------|------|-------------|
  | `policyName` | String | Name of the policy. |
  | `policyDocument` | String | The policy document JSON. |
  | `policyType` | String | The type of policy (e.g., `RETENTION_POLICY`). |
  | `scope` | String | The scope of the policy. |
  | `selectionCriteria` | String | The selection criteria for the policy. |
  | `accountId` | String | The AWS account ID. |
  | `lastUpdatedTime` | Long | Timestamp of when the policy was last updated. |

- Print the created policy details.
- Note: Account-level retention policies are Region-specific. To apply a policy across multiple Regions, create it separately in each Region.

---

### Step 3: Verify the account-level retention policy

Confirm the policy was created and is active.

- Call `DescribeAccountPolicies` with `policyType` set to `RETENTION_POLICY`.
- Optionally filter by `policyName` set to `sdk-example-retention-policy`.
- Print the returned policies, confirming the retention policy exists with the expected configuration.

**DescribeAccountPolicies Parameters:**

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `policyType` | String | Yes | The type of policy to retrieve. Valid values: `DATA_PROTECTION_POLICY`, `SUBSCRIPTION_FILTER_POLICY`, `FIELD_INDEX_POLICY`, `TRANSFORMER_POLICY`, `METRIC_EXTRACTION_POLICY`, `RETENTION_POLICY`. |
| `policyName` | String | No | Filter to only the policy with this name. |
| `accountIdentifiers` | Array of String | No | For cross-account monitoring, specify source account IDs. Max 1 item, fixed 12-digit format. |
| `nextToken` | String | No | Pagination token from a previous call. |

---

### Step 4: Inspect log group retention details

Verify how the account-level retention policy affects individual log groups.

- Call `DescribeLogGroups` with `logGroupNamePrefix` set to `sdk-example-`.
- For each returned log group, inspect:
  - `logGroupName`: The name of the log group.
  - `logGroupClass`: The log class (`STANDARD` or `ESSENTIALS`).
  - `retentionInDays`: The effective retention period in days.
  - `retentionPolicyName`: If present, indicates the name of the account-level retention policy that set the retention. If the retention was set directly on the log group, this field is absent.
- Print a summary table of log groups showing their class, retention, and whether retention is governed by the account-level policy.
- Note the interaction: A log group with a direct (log-group-level) retention policy will show both its `retentionInDays` and may have a `retentionPolicyName` indicating the account-level policy, depending on the enforcement mode. The account-level retention policy applies as a minimum or override based on the `enforcementMode`.

**DescribeLogGroups Parameters:**

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `logGroupNamePrefix` | String | No | Filter by prefix. Mutually exclusive with `logGroupNamePattern`. |
| `logGroupClass` | String | No | Filter by log class. Valid values: `STANDARD`, `INFREQUENT_ACCESS`, `DELIVERY`. |
| `limit` | Integer | No | Maximum items returned (1-50). |
| `nextToken` | String | No | Pagination token. |

**DescribeLogGroups response LogGroup fields (relevant subset):**

| Field | Type | Description |
|-------|------|-------------|
| `logGroupName` | String | The name of the log group. |
| `logGroupClass` | String | The class of the log group (e.g., `STANDARD`, `ESSENTIALS`). |
| `retentionInDays` | Integer | The number of days log events are retained. |
| `retentionPolicyName` | String | Name of the account-level retention policy that set the retention, if applicable. |
| `storedBytes` | Long | The number of bytes stored in the log group. |
| `arn` | String | The ARN of the log group. |
| `creationTime` | Long | The creation time of the log group (epoch milliseconds). |

---

### Step 5: Preview deletion of account-level retention policy with dry run

Before deleting the retention policy, preview the impact.

- Call `DeleteAccountPolicy` with:
  - `policyName`: `sdk-example-retention-policy`
  - `policyType`: `RETENTION_POLICY`
  - `dryRun`: `true`
- The dry run returns a `dryRunResult` showing how retention would change if the policy were removed (e.g., log groups that had retention set by the account-level policy may revert to no expiration or their individual retention policy).
- Print the dry run results.

**DeleteAccountPolicy Parameters:**

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `policyName` | String | Yes | The name of the policy to delete. |
| `policyType` | String | Yes | The type of policy to delete. Valid values: `DATA_PROTECTION_POLICY`, `SUBSCRIPTION_FILTER_POLICY`, `FIELD_INDEX_POLICY`, `TRANSFORMER_POLICY`, `METRIC_EXTRACTION_POLICY`, `RETENTION_POLICY`. |
| `dryRun` | Boolean | No | When `true`, previews impact without deleting. Valid only for `RETENTION_POLICY`. Default: `false`. |

---

### Step 6: Delete the account-level retention policy

After reviewing the dry run, proceed with the actual deletion.

- Call `DeleteAccountPolicy` with:
  - `policyName`: `sdk-example-retention-policy`
  - `policyType`: `RETENTION_POLICY`
  - `dryRun`: `false` (or omitted)
- Confirm the policy was deleted by calling `DescribeAccountPolicies` with `policyType` set to `RETENTION_POLICY` and verifying the policy no longer appears.
- Note: Deleting an account-level retention policy stops it from applying to log groups. Log-group-level policies remain in effect.

---

### Cleanup

Remove all resources created during the scenario:

1. **Delete the Standard log group:**
   - Call `DeleteLogGroup` with `logGroupName` set to `sdk-example-standard-logs`.
   - This permanently deletes the log group and all archived log events.

2. **Delete the Essentials log group:**
   - Call `DeleteLogGroup` with `logGroupName` set to `sdk-example-essentials-logs`.

3. **Verify cleanup (optional):**
   - Call `DescribeLogGroups` with `logGroupNamePrefix` set to `sdk-example-` and confirm no log groups are returned.

**DeleteLogGroup Parameters:**

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `logGroupName` | String | Yes | The name of the log group to delete. Length: 1-512 characters. |

---

### Outcome

After completing this scenario, the user will have demonstrated:

- **Essentials log class**: How to create log groups using the Essentials (formerly Infrequent Access) log class, which offers lower ingestion costs for infrequently accessed logs while supporting core CloudWatch Logs features like Insights queries, cross-account analytics, and encryption.
- **Account-level retention policies**: How to create retention policies that apply to all (or a scoped subset of) log groups in an account, eliminating the need to manage retention individually per log group.
- **Dry run preview**: How to use the `dryRun` parameter on both `PutAccountPolicy` and `DeleteAccountPolicy` to preview the impact of retention policy changes before applying them, including counts of affected log groups and per-log-group impact details.
- **Policy enforcement modes**: The difference between `RETROACTIVE` (applies to existing and new log groups) and `PROSPECTIVE` (applies only to new log groups) enforcement modes.
- **Policy lifecycle management**: The full create-read-delete lifecycle of account-level retention policies using `PutAccountPolicy`, `DescribeAccountPolicies`, and `DeleteAccountPolicy`.
- **Conflict resolution**: How account-level and log-group-level retention policies interact.

---

## Errors

The following table lists the single most relevant exception for each action used in this scenario:

| Action | Exception | Handling |
|--------|-----------|----------|
| `CreateLogGroup` | `ResourceAlreadyExistsException` | Catch this error if the log group already exists. Log a warning and continue, as the log group can be reused for the scenario. |
| `CreateLogStream` | `ResourceAlreadyExistsException` | Catch this error if the log stream already exists. Log a warning and continue. |
| `PutLogEvents` | `InvalidParameterException` | Catch this error if log event parameters are malformed (e.g., invalid timestamps). Log the error and verify event format. |
| `PutRetentionPolicy` | `ResourceNotFoundException` | Catch this error if the target log group does not exist. Ensure the log group was created successfully before setting retention. |
| `DescribeLogGroups` | `InvalidParameterException` | Catch this error if parameters such as prefix or limit are malformed. Verify parameter values and retry. |
| `PutAccountPolicy` | `InvalidParameterException` | Catch this error if any parameter is incorrect, such as an invalid policyDocument JSON format or unsupported retentionInDays value. Verify the policy document structure and try again. |
| `DescribeAccountPolicies` | `ResourceNotFoundException` | Catch this error if the specified policy name does not exist. Verify the policy name and type are correct. |
| `DeleteAccountPolicy` | `ResourceNotFoundException` | Catch this error if the policy to delete does not exist. Log a message that the policy was already deleted or never created. |
| `DeleteLogGroup` | `ResourceNotFoundException` | Catch this error if the log group does not exist. Log a message and continue cleanup, as the group may have been deleted already. |

---

## Metadata

| Action/Scenario | Metadata File | Metadata Key |
|----------------|---------------|-------------|
| CloudWatch Logs Hello | cloudwatch-logs_metadata.yaml | cloudwatch-logs_Hello |
| CloudWatch Logs Account-Level Retention Basics Scenario | cloudwatch-logs_metadata.yaml | cloudwatch-logs_Scenario_AccountRetention |
| CreateLogGroup | cloudwatch-logs_metadata.yaml | cloudwatch-logs_CreateLogGroup |
| CreateLogStream | cloudwatch-logs_metadata.yaml | cloudwatch-logs_CreateLogStream |
| PutLogEvents | cloudwatch-logs_metadata.yaml | cloudwatch-logs_PutLogEvents |
| DescribeLogGroups | cloudwatch-logs_metadata.yaml | cloudwatch-logs_DescribeLogGroups |
| PutRetentionPolicy | cloudwatch-logs_metadata.yaml | cloudwatch-logs_PutRetentionPolicy |
| PutAccountPolicy | cloudwatch-logs_metadata.yaml | cloudwatch-logs_PutAccountPolicy |
| DescribeAccountPolicies | cloudwatch-logs_metadata.yaml | cloudwatch-logs_DescribeAccountPolicies |
| DeleteAccountPolicy | cloudwatch-logs_metadata.yaml | cloudwatch-logs_DeleteAccountPolicy |
| DeleteLogGroup | cloudwatch-logs_metadata.yaml | cloudwatch-logs_DeleteLogGroup |
