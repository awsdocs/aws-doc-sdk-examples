# Amazon Data Firehose Hello World Specification

This specification describes a minimal, standalone Hello World program for Amazon Data Firehose. The program demonstrates that the Firehose client is correctly configured by calling the `ListDeliveryStreams` API operation and printing the results. This is a Hello-only example — it does not include a multi-step scenario, wrapper class, or resource setup/cleanup.

### Resources

No additional AWS resources are required. The program lists existing Firehose delivery streams in the caller's account. If no streams exist, the program succeeds and reports that no streams were found.

### Relevant documentation

* [What is Amazon Data Firehose?](https://docs.aws.amazon.com/firehose/latest/dev/what-is-this-service.html)
* [ListDeliveryStreams API Reference](https://docs.aws.amazon.com/firehose/latest/APIReference/API_ListDeliveryStreams.html)
* [Amazon Data Firehose API Reference](https://docs.aws.amazon.com/firehose/latest/APIReference/Welcome.html)

### API Actions Used

* [ListDeliveryStreams](https://docs.aws.amazon.com/firehose/latest/APIReference/API_ListDeliveryStreams.html) — Lists Firehose delivery streams in alphabetical order.

## Hello Amazon Data Firehose

The Hello program performs the following steps:

1. **Initialize the Firehose client** — Create a Firehose service client with default configuration (region from environment or config).

2. **Call `ListDeliveryStreams`** — Invoke the `ListDeliveryStreams` operation with no parameters (all defaults). This returns:
   - `DeliveryStreamNames` — An array of delivery stream name strings (alphabetically ordered).
   - `HasMoreDeliveryStreams` — A boolean indicating whether additional streams exist beyond those returned.

3. **Print the results** — Display the list of delivery stream names to the console.
   - If the list is empty, print a message such as: "No Firehose delivery streams found in this account/region."
   - If streams are found, print each stream name. For example:
     ```
     Hello, Amazon Data Firehose! Here are your delivery streams:
       - my-s3-delivery-stream
       - analytics-stream
       - logs-to-redshift
     ```
   - If `HasMoreDeliveryStreams` is true, print a note indicating additional streams exist.

### `ListDeliveryStreams` Details

**Description:** Lists Firehose delivery streams in alphabetical order of their names. When called with no parameters, it returns up to 10 stream names (the default limit).

**Request Parameters (all optional):**

| Parameter | Type | Description |
| - | - | - |
| `DeliveryStreamType` | String | Filter by stream type. Valid values: `DirectPut`, `KinesisStreamAsSource`, `MSKAsSource`, `DatabaseAsSource`. If omitted, streams of all types are returned. |
| `ExclusiveStartDeliveryStreamName` | String | The name of the stream to start listing after (for pagination). Min length 1, max length 64. Pattern: `[a-zA-Z0-9_.-]+` |
| `Limit` | Integer | Maximum number of streams to return. Valid range: 1–10000. Default: 10. |

**Response Elements:**

| Element | Type | Description |
| - | - | - |
| `DeliveryStreamNames` | Array of strings | The names of the Firehose delivery streams. Each name: min length 1, max length 64, pattern `[a-zA-Z0-9_.-]+`. |
| `HasMoreDeliveryStreams` | Boolean | Indicates whether there are more streams available beyond those returned. |

**Note:** For this Hello example, the program calls `ListDeliveryStreams` with no parameters. Pagination is not required for a Hello program, but implementations may optionally note when `HasMoreDeliveryStreams` is true.

## Errors

SDK code examples include basic exception handling. The table below describes the most relevant exception for the action used in this Hello example.

| Action | Exception | Handling |
| - | - | - |
| `ListDeliveryStreams` | `AccessDeniedException` | Inform the user that their IAM credentials lack the `firehose:ListDeliveryStreams` permission and suggest verifying their IAM policy. |

**Note:** `ListDeliveryStreams` has no action-specific exceptions. Only [common Firehose API errors](https://docs.aws.amazon.com/firehose/latest/APIReference/CommonErrors.html) apply, such as `AccessDeniedException` (HTTP 403), `ThrottlingException` (HTTP 400), `InternalFailure` (HTTP 500), and `ServiceUnavailable` (HTTP 503).

## Metadata

| action / scenario | metadata file | metadata key |
| - | - | - |
| `ListDeliveryStreams` | firehose_metadata.yaml | firehose_ListDeliveryStreams |
| `Firehose Hello` | firehose_metadata.yaml | firehose_Hello |
