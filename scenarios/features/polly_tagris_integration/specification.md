# Amazon Polly Tagging (Tagris Integration) Specification

**DRAFT** — This specification describes a scenario demonstrating the new Amazon Polly Tagris integration feature. Amazon Polly now supports tagging lexicons, enabling customers to organize lexicon resources and control access using tag-based (attribute-based access control, or ABAC) IAM policies. The scenario walks through creating a lexicon with tags, managing those tags, verifying tag-based organization, synthesizing speech with the tagged lexicon, and cleaning up resources.

This specification is language-agnostic. Implementations should follow idioms appropriate to the target SDK language.

### Resources

- No additional AWS resources (such as S3 buckets or IAM roles) are required beyond a configured Amazon Polly client.

### Relevant documentation

- [What is Amazon Polly?](https://docs.aws.amazon.com/polly/latest/dg/what-is.html)
- [Amazon Polly API Reference](https://docs.aws.amazon.com/polly/latest/APIReference/Welcome.html)
- [Managing Lexicons](https://docs.aws.amazon.com/polly/latest/dg/managing-lexicons.html)
- [Amazon Polly API Permissions Reference](https://docs.aws.amazon.com/polly/latest/dg/api-permissions-reference.html)
- [TagResource API Reference](https://docs.aws.amazon.com/polly/latest/APIReference/API_TagResource.html)
- [UntagResource API Reference](https://docs.aws.amazon.com/polly/latest/APIReference/API_UntagResource.html)
- [ListTagsForResource API Reference](https://docs.aws.amazon.com/polly/latest/APIReference/API_ListTagsForResource.html)
- [PutLexicon API Reference](https://docs.aws.amazon.com/polly/latest/APIReference/API_PutLexicon.html)
- [SynthesizeSpeech API Reference](https://docs.aws.amazon.com/polly/latest/APIReference/API_SynthesizeSpeech.html)
- [Actions, resources, and condition keys for Amazon Polly](https://docs.aws.amazon.com/service-authorization/latest/reference/list_polly.html)

### API Actions Used

- [DescribeVoices](https://docs.aws.amazon.com/polly/latest/APIReference/API_DescribeVoices.html) — Returns the list of voices available for speech synthesis.
- [PutLexicon](https://docs.aws.amazon.com/polly/latest/APIReference/API_PutLexicon.html) — Stores a pronunciation lexicon. **New**: now accepts an optional `Tags` parameter to apply tags at creation time.
- [GetLexicon](https://docs.aws.amazon.com/polly/latest/APIReference/API_GetLexicon.html) — Retrieves the content and attributes (including the lexicon ARN) of a pronunciation lexicon.
- [ListLexicons](https://docs.aws.amazon.com/polly/latest/APIReference/API_ListLexicons.html) — Returns a list of pronunciation lexicons stored in a region.
- [TagResource](https://docs.aws.amazon.com/polly/latest/APIReference/API_TagResource.html) — **New**. Adds tags to a Polly lexicon resource identified by its ARN.
- [UntagResource](https://docs.aws.amazon.com/polly/latest/APIReference/API_UntagResource.html) — **New**. Removes tags from a Polly lexicon resource identified by its ARN.
- [ListTagsForResource](https://docs.aws.amazon.com/polly/latest/APIReference/API_ListTagsForResource.html) — **New**. Lists all tags associated with a Polly lexicon resource.
- [SynthesizeSpeech](https://docs.aws.amazon.com/polly/latest/APIReference/API_SynthesizeSpeech.html) — Synthesizes UTF-8 input text into a stream of audio bytes.
- [DeleteLexicon](https://docs.aws.amazon.com/polly/latest/APIReference/API_DeleteLexicon.html) — Deletes a pronunciation lexicon from a region.

---

## Hello Polly

The Hello Polly example verifies connectivity to the Amazon Polly service by calling `DescribeVoices`.

1. Create an Amazon Polly client with default configuration.
2. Call `DescribeVoices` with no parameters (or optionally filter by `LanguageCode`, e.g., `en-US`).
3. Iterate over the returned `Voices` list and display each voice's `Name`, `Id`, `Gender`, `LanguageCode`, and `SupportedEngines`.
4. If the call succeeds and returns at least one voice, print a success confirmation.
5. Handle `ServiceFailureException` by printing an appropriate error message.

### DescribeVoices

- **Description**: Returns voices available for speech synthesis. You can filter by engine type or language.
- **Parameters**:
  | Parameter | Type | Required | Description |
  |---|---|---|---|
  | Engine | String | No | Filter by engine: `standard`, `neural`, `long-form`, or `generative`. |
  | LanguageCode | String | No | Filter by language code (e.g., `en-US`, `fr-FR`). |
  | IncludeAdditionalLanguageCodes | Boolean | No | If true, returns bilingual voices that use the specified language as an additional language. |
  | NextToken | String | No | Pagination token from a previous response. |
- **Response**: `Voices` (list of Voice objects), `NextToken` (String, optional).
- **Errors**: `InvalidNextTokenException`, `ServiceFailureException`.

---

## Scenario

This scenario demonstrates the full lifecycle of Amazon Polly's new tagging integration: creating a lexicon with tags, managing tags with the new TagResource/UntagResource/ListTagsForResource APIs, using the tagged lexicon for speech synthesis, and cleaning up.

### Setup

1. Create an Amazon Polly client.
2. Define a PLS lexicon content string in valid PLS XML format. For example, define a lexicon that maps the abbreviation "W3C" to "World Wide Web Consortium".
3. Define a lexicon name (e.g., `TagDemoLexicon`). The name must match `[0-9A-Za-z]{1,20}`.

### Step 1: Create a lexicon with tags using PutLexicon

Call `PutLexicon` to create a pronunciation lexicon and apply tags at creation time.

- **Parameters**:
  | Parameter | Type | Required | Description |
  |---|---|---|---|
  | Name | String | Yes | Lexicon name. Must match `[0-9A-Za-z]{1,20}`. |
  | Content | String | Yes | PLS lexicon content in valid XML format. |
  | Tags | List of Tag | No | **New parameter (Tagris integration)**. A list of key-value tag pairs to apply to the lexicon at creation. Each tag has a `Key` (string) and `Value` (string). |

- **Response**: Empty on success (HTTP 200).
- **Errors**: `InvalidLexiconException`, `UnsupportedPlsAlphabetException`, `UnsupportedPlsLanguageException`, `LexiconSizeExceededException`, `MaxLexemeLengthExceededException`, `MaxLexiconsNumberExceededException`, `ServiceFailureException`.

In this step, create the lexicon with at least two tags:
- `Environment` = `Development`
- `Project` = `PollyTagDemo`

Print a confirmation that the lexicon was created with tags.

### Step 2: Retrieve the lexicon ARN using GetLexicon

Call `GetLexicon` to retrieve the lexicon details, including its ARN which is needed for the tagging APIs.

- **Parameters**:
  | Parameter | Type | Required | Description |
  |---|---|---|---|
  | Name | String | Yes | The name of the lexicon to retrieve. |

- **Response**:
  | Field | Type | Description |
  |---|---|---|
  | Lexicon | Object | Contains `Name` (String) and `Content` (String). |
  | LexiconAttributes | Object | Contains `Alphabet` (String), `LanguageCode` (String), `LastModified` (DateTime), `LexemesCount` (Integer), `LexiconArn` (String), `Size` (Integer). |

- **Errors**: `LexiconNotFoundException`, `ServiceFailureException`.

Extract the `LexiconArn` from the `LexiconAttributes` in the response. Print the ARN and the lexicon's metadata (language, alphabet, lexeme count, size).

### Step 3: List tags on the lexicon using ListTagsForResource

Call `ListTagsForResource` to verify the tags that were applied during creation.

- **Parameters**:
  | Parameter | Type | Required | Description |
  |---|---|---|---|
  | ResourceArn | String | Yes | The ARN of the Polly lexicon resource. |

- **Response**:
  | Field | Type | Description |
  |---|---|---|
  | Tags | List of Tag | Each tag has `Key` (String) and `Value` (String). |

- **Errors**: `ResourceNotFoundException`, `ServiceFailureException`, `ValidationException`.

Print each tag's key and value. Verify that the two tags (`Environment` and `Project`) from creation are present.

### Step 4: Add additional tags using TagResource

Call `TagResource` to add more tags to the lexicon.

- **Parameters**:
  | Parameter | Type | Required | Description |
  |---|---|---|---|
  | ResourceArn | String | Yes | The ARN of the Polly lexicon resource. |
  | Tags | List of Tag | Yes | Tags to add. Each tag has `Key` (String) and `Value` (String). |

- **Response**: Empty on success.
- **Errors**: `ResourceNotFoundException`, `ServiceFailureException`, `ValidationException`.

Add a new tag:
- `Team` = `TextToSpeech`

Print a confirmation that the new tag was added.

### Step 5: Verify tags after addition using ListTagsForResource

Call `ListTagsForResource` again to confirm the lexicon now has three tags.

Print all tags and verify the new `Team` tag is present alongside the original two.

### Step 6: Remove a tag using UntagResource

Call `UntagResource` to remove a tag from the lexicon.

- **Parameters**:
  | Parameter | Type | Required | Description |
  |---|---|---|---|
  | ResourceArn | String | Yes | The ARN of the Polly lexicon resource. |
  | TagKeys | List of String | Yes | The list of tag keys to remove. |

- **Response**: Empty on success.
- **Errors**: `ResourceNotFoundException`, `ServiceFailureException`, `ValidationException`.

Remove the `Project` tag. Print a confirmation.

### Step 7: Verify tags after removal using ListTagsForResource

Call `ListTagsForResource` to confirm the `Project` tag was removed and only `Environment` and `Team` remain.

Print the remaining tags.

### Step 8: Use the tagged lexicon for speech synthesis with SynthesizeSpeech

Demonstrate that the tagged lexicon works normally with speech synthesis.

Call `SynthesizeSpeech` using the lexicon for pronunciation customization.

- **Parameters**:
  | Parameter | Type | Required | Description |
  |---|---|---|---|
  | Text | String | Yes | The input text to synthesize. |
  | OutputFormat | String | Yes | Format for the audio stream: `mp3`, `ogg_vorbis`, `pcm`, or `json`. |
  | VoiceId | String | Yes | Voice ID (e.g., `Joanna`, `Matthew`). |
  | Engine | String | No | Engine type: `standard`, `neural`, `long-form`, or `generative`. |
  | LexiconNames | List of String | No | List of lexicon names to apply during synthesis. |
  | TextType | String | No | `text` or `ssml`. |
  | LanguageCode | String | No | Optional language code override. |
  | SampleRate | String | No | Audio frequency in Hz. |
  | SpeechMarkTypes | List of String | No | Types of speech marks to return. |

- **Response**:
  | Field | Type | Description |
  |---|---|---|
  | AudioStream | Binary stream | The audio stream containing synthesized speech. |
  | ContentType | String | The media type of the audio (e.g., `audio/mpeg`). |
  | RequestCharacters | Integer | Number of characters synthesized. |

- **Errors**: `TextLengthExceededException`, `InvalidSsmlException`, `LexiconNotFoundException`, `ServiceFailureException`, `InvalidSampleRateException`, `EngineNotSupportedException`, `MarksNotSupportedForFormatException`, `SsmlMarksNotSupportedForTextTypeException`, `LanguageNotSupportedException`.

Use text that exercises the lexicon mapping (e.g., "The W3C maintains web standards."). Specify `LexiconNames` including the created lexicon. Save or play the resulting audio stream. Print the content type and number of characters synthesized.

### Step 9: List all lexicons using ListLexicons

Call `ListLexicons` to display all lexicons in the region, showing how tagged lexicons appear alongside other lexicons.

- **Parameters**:
  | Parameter | Type | Required | Description |
  |---|---|---|---|
  | NextToken | String | No | Pagination token from a previous response. |

- **Response**:
  | Field | Type | Description |
  |---|---|---|
  | Lexicons | List of LexiconDescription | Each has `Name` (String) and `Attributes` (LexiconAttributes including `LexiconArn`). |
  | NextToken | String | Pagination token, if the response is truncated. |

- **Errors**: `InvalidNextTokenException`, `ServiceFailureException`.

Handle pagination if `NextToken` is present. Print each lexicon's name, ARN, language, and last modified date.

### Cleanup

1. Call `DeleteLexicon` with the lexicon name to remove the lexicon created in this scenario.
   - **Parameters**: `Name` (String, required) — the lexicon name.
   - **Response**: Empty on success.
   - **Errors**: `LexiconNotFoundException`, `ServiceFailureException`.
2. Print a confirmation that the lexicon was deleted.
3. Handle any errors gracefully (e.g., if the lexicon was already deleted).

### Outcome

After running the scenario, the user will have:

1. Created a pronunciation lexicon with tags applied at creation time using the enhanced `PutLexicon` API.
2. Retrieved lexicon attributes including the ARN needed for tagging operations.
3. Listed tags on the lexicon to verify creation-time tags using `ListTagsForResource`.
4. Added new tags to an existing lexicon using `TagResource`.
5. Removed specific tags from a lexicon using `UntagResource`.
6. Verified tag changes at each step.
7. Demonstrated that tagged lexicons work seamlessly with `SynthesizeSpeech`.
8. Listed all lexicons in the region.
9. Cleaned up by deleting the demo lexicon.

This scenario demonstrates how the Tagris integration enables customers to organize their Polly lexicon resources with tags and lays the foundation for tag-based access control (ABAC) using IAM policies.

---

## Errors

| Action | Exception | Handling |
|---|---|---|
| DescribeVoices | ServiceFailureException | Log the service failure and retry. If persistent, alert the user and exit. |
| PutLexicon | InvalidLexiconException | Inform the user that the lexicon content is invalid PLS XML. Verify the XML structure and content, then retry. |
| GetLexicon | LexiconNotFoundException | Inform the user that the specified lexicon does not exist. Verify the name and region, then retry. |
| ListTagsForResource | ResourceNotFoundException | Inform the user that the resource ARN is invalid or the resource was deleted. Verify the ARN and retry. |
| TagResource | ResourceNotFoundException | Inform the user that the resource ARN is invalid or the resource was deleted. Verify the ARN and retry. |
| UntagResource | ResourceNotFoundException | Inform the user that the resource ARN is invalid or the resource was deleted. Verify the ARN and retry. |
| SynthesizeSpeech | TextLengthExceededException | Inform the user the input text exceeds the maximum allowed length. Reduce text size and retry. |
| ListLexicons | InvalidNextTokenException | Inform the user the pagination token is invalid. Restart the listing from the beginning without a token. |
| DeleteLexicon | LexiconNotFoundException | Log that the lexicon was not found (it may have already been deleted). Continue cleanup gracefully. |

---

## Metadata

| Action/Scenario | Metadata File | Metadata Key |
|---|---|---|
| Polly Hello | polly_metadata.yaml | polly_Hello |
| Polly Basics Scenario | polly_metadata.yaml | polly_Basics |
| DescribeVoices | polly_metadata.yaml | polly_DescribeVoices |
| PutLexicon | polly_metadata.yaml | polly_PutLexicon |
| GetLexicon | polly_metadata.yaml | polly_GetLexicon |
| ListTagsForResource | polly_metadata.yaml | polly_ListTagsForResource |
| TagResource | polly_metadata.yaml | polly_TagResource |
| UntagResource | polly_metadata.yaml | polly_UntagResource |
| SynthesizeSpeech | polly_metadata.yaml | polly_SynthesizeSpeech |
| ListLexicons | polly_metadata.yaml | polly_ListLexicons |
| DeleteLexicon | polly_metadata.yaml | polly_DeleteLexicon |
