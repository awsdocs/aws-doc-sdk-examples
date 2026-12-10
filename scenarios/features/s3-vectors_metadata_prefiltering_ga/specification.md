# Amazon S3 Vectors Metadata Prefiltering Specification

> **DRAFT** — This specification describes a scenario that demonstrates the Amazon S3 Vectors service with a focus on the new metadata prefiltering capability (ENHANCED index mode). The scenario walks through creating vector resources, storing vectors with metadata, querying with metadata filters using the new ENHANCED mode for higher recall, and managing index modes at both the bucket and individual index level.

Amazon S3 Vectors now supports metadata prefiltering, which applies metadata filters *before* the vector similarity search rather than during it. This approach provides higher recall on filtered queries, ensuring that the most relevant results are returned even when metadata filters significantly narrow the candidate set. Users can enable this capability by setting the index mode to `ENHANCED` — either as the default for new indexes in a vector bucket or on individual existing indexes.

### Resources

- An AWS account with permissions to use the S3 Vectors API (`s3vectors:*` actions).
- No additional AWS resources are required beyond the S3 Vectors service itself.

### Relevant documentation

- [What is Amazon S3 Vectors?](https://docs.aws.amazon.com/AmazonS3/latest/userguide/s3-vectors.html)
- [Amazon S3 Vectors API Reference](https://docs.aws.amazon.com/AmazonS3/latest/API/Welcome.html)
- [Vector buckets overview](https://docs.aws.amazon.com/AmazonS3/latest/userguide/vector-buckets.html)
- [Metadata filtering in S3 Vectors](https://docs.aws.amazon.com/AmazonS3/latest/userguide/s3-vectors-metadata-filtering.html)
- [CreateVectorBucket API](https://docs.aws.amazon.com/AmazonS3/latest/API/API_S3VectorBuckets_CreateVectorBucket.html)
- [CreateIndex API](https://docs.aws.amazon.com/AmazonS3/latest/API/API_S3VectorBuckets_CreateIndex.html)
- [PutVectors API](https://docs.aws.amazon.com/AmazonS3/latest/API/API_S3VectorBuckets_PutVectors.html)
- [QueryVectors API](https://docs.aws.amazon.com/AmazonS3/latest/API/API_S3VectorBuckets_QueryVectors.html)
- [GetIndex API](https://docs.aws.amazon.com/AmazonS3/latest/API/API_S3VectorBuckets_GetIndex.html)
- [PutVectorBucketDefaultIndexMode API](https://docs.aws.amazon.com/AmazonS3/latest/API/API_S3VectorBuckets_PutVectorBucketDefaultIndexMode.html)
- [UpdateIndexMode API](https://docs.aws.amazon.com/AmazonS3/latest/API/API_S3VectorBuckets_UpdateIndexMode.html)
- [DeleteIndex API](https://docs.aws.amazon.com/AmazonS3/latest/API/API_S3VectorBuckets_DeleteIndex.html)
- [DeleteVectorBucket API](https://docs.aws.amazon.com/AmazonS3/latest/API/API_S3VectorBuckets_DeleteVectorBucket.html)

### API Actions Used

- [CreateVectorBucket](https://docs.aws.amazon.com/AmazonS3/latest/API/API_S3VectorBuckets_CreateVectorBucket.html) — Creates a vector bucket in the specified AWS Region.
- [CreateIndex](https://docs.aws.amazon.com/AmazonS3/latest/API/API_S3VectorBuckets_CreateIndex.html) — Creates a vector index within a vector bucket, specifying dimension, distance metric, and data type.
- [PutVectors](https://docs.aws.amazon.com/AmazonS3/latest/API/API_S3VectorBuckets_PutVectors.html) — Adds one or more vectors (with optional metadata) to a vector index.
- [QueryVectors](https://docs.aws.amazon.com/AmazonS3/latest/API/API_S3VectorBuckets_QueryVectors.html) — Performs approximate nearest neighbor search with optional metadata filtering and the new `queryMode` parameter.
- [GetIndex](https://docs.aws.amazon.com/AmazonS3/latest/API/API_S3VectorBuckets_GetIndex.html) — Returns the attributes of a vector index.
- [PutVectorBucketDefaultIndexMode](https://docs.aws.amazon.com/AmazonS3/latest/API/API_S3VectorBuckets_PutVectorBucketDefaultIndexMode.html) — Updates the default index mode for a vector bucket (new indexes created after the call inherit the default).
- [UpdateIndexMode](https://docs.aws.amazon.com/AmazonS3/latest/API/API_S3VectorBuckets_UpdateIndexMode.html) — Updates the mode of an existing vector index to `ENHANCED` or `CLASSIC`.
- [DeleteIndex](https://docs.aws.amazon.com/AmazonS3/latest/API/API_S3VectorBuckets_DeleteIndex.html) — Deletes a vector index.
- [DeleteVectorBucket](https://docs.aws.amazon.com/AmazonS3/latest/API/API_S3VectorBuckets_DeleteVectorBucket.html) — Deletes a vector bucket.

---

## Hello S3 Vectors

The Hello S3 Vectors example is a minimal example that verifies the caller can connect to the S3 Vectors service. It calls the `ListVectorBuckets` action, which returns a list of all vector buckets owned by the authenticated sender. This is analogous to "Hello, World!" for S3 Vectors — it requires no pre-existing resources and confirms that credentials and permissions are configured correctly.

**ListVectorBuckets**

- **Purpose**: Returns a list of all vector buckets owned by the caller in the current AWS Region.
- **Parameters**:
  - `maxResults` (integer, optional) — Maximum number of vector buckets to return per page. Default is 100.
  - `nextToken` (string, optional) — Pagination token from a previous response.
- **Response**:
  - `vectorBuckets` — Array of vector bucket summary objects, each containing `vectorBucketName`, `vectorBucketArn`, and `creationTime`.
  - `nextToken` — Pagination token for subsequent requests (empty if no more results).
- **Pagination**: If the response includes a `nextToken`, make additional calls passing the token to retrieve remaining results.
- **Errors**: `AccessDeniedException`, `InternalServerException`, `ServiceUnavailableException`.

---

## Scenario

### S3 Vectors Metadata Prefiltering — Basics Scenario

This scenario demonstrates a complete workflow for Amazon S3 Vectors with an emphasis on the new metadata prefiltering capability (ENHANCED index mode). It creates vector resources, stores vectors with rich metadata, compares query recall between CLASSIC and ENHANCED modes, and manages index modes at both the bucket and individual index level.

### Setup

1. Create an S3 Vectors client for the target AWS Region.
2. Choose unique names for the vector bucket (e.g., `my-vectors-prefilter-demo`) and the vector indexes (e.g., `product-index`).

### Step 1: Create a vector bucket

Call **CreateVectorBucket** to create a new vector bucket.

- **Request parameters**:
  - `vectorBucketName` (string, required) — The name for the vector bucket. Must be 3–63 characters, lowercase letters, numbers, and hyphens. Must be unique in the AWS account and Region.
  - `encryptionConfiguration` (object, optional) — Encryption settings. Defaults to SSE-S3 (`AES256`). Can optionally specify SSE-KMS with a `kmsKeyArn`.
- **Response**:
  - `vectorBucketArn` — The ARN of the newly created vector bucket.
- **Behavior**: The bucket is created in the Region associated with the client. By default, new vector indexes in this bucket use the `CLASSIC` index mode.

### Step 2: Set the bucket default index mode to ENHANCED

Call **PutVectorBucketDefaultIndexMode** to set the default index mode for new indexes in the vector bucket to `ENHANCED`. This ensures that any vector indexes created after this call automatically use metadata prefiltering.

- **Request parameters**:
  - `vectorBucketName` (string) — The name of the vector bucket to update. Alternatively, provide `vectorBucketArn`.
  - `defaultIndexMode` (string, required) — The default mode to assign. Valid values: `CLASSIC`, `ENHANCED`.
    - `CLASSIC` — Applies metadata filters *during* the vector search.
    - `ENHANCED` — Applies metadata filters *before* the vector search, providing higher recall on filtered queries.
- **Response**: HTTP 200 with an empty body on success.
- **Behavior**: This change only affects indexes created *after* the call. Existing indexes retain their current mode.

### Step 3: Create a vector index

Call **CreateIndex** to create a vector index inside the vector bucket. Because the bucket default was set to `ENHANCED` in Step 2, this index automatically uses metadata prefiltering.

- **Request parameters**:
  - `vectorBucketName` (string) — The name of the vector bucket.
  - `indexName` (string, required) — The name of the vector index. Must be 3–63 characters.
  - `dataType` (string, required) — The data type for vectors. Currently only `float32` is supported.
  - `dimension` (integer, required) — The number of dimensions for vectors. Must be between 1 and 4096.
  - `distanceMetric` (string, required) — The distance metric for similarity search. Valid values: `cosine`, `euclidean`.
  - `metadataConfiguration` (object, optional) — Configuration for metadata. Contains `nonFilterableMetadataKeys`, a list of metadata keys that are stored but cannot be used as query filters.
- **Response**:
  - `indexArn` — The ARN of the newly created vector index.
- **Example configuration**: Create an index with 384 dimensions, cosine distance, and mark `description` as a non-filterable metadata key (stored for retrieval only).

### Step 4: Verify the index configuration

Call **GetIndex** to confirm the vector index was created with the expected attributes.

- **Request parameters**:
  - `vectorBucketName` (string) — The name of the vector bucket.
  - `indexName` (string) — The name of the vector index.
- **Response**:
  - `index` — An object containing: `vectorBucketName`, `indexName`, `indexArn`, `creationTime`, `dataType`, `dimension`, `distanceMetric`, `metadataConfiguration`, and `encryptionConfiguration`.
- **Validation**: Confirm that the `dimension`, `distanceMetric`, and `dataType` match the values specified during creation.

### Step 5: Add vectors with metadata

Call **PutVectors** to insert vectors with associated metadata into the index. Each vector includes a key (unique identifier), vector data (as float32 values), and optional metadata key-value pairs.

- **Request parameters**:
  - `vectorBucketName` (string) — The vector bucket name.
  - `indexName` (string) — The vector index name.
  - `vectors` (array, required) — An array of 1–500 vector objects, each containing:
    - `key` (string, required) — A unique identifier for the vector within the index.
    - `data` (VectorData, required) — The vector values as float32. Must match the index dimension.
    - `metadata` (JSON, optional) — Key-value pairs of metadata. All keys not listed in `nonFilterableMetadataKeys` are filterable.
- **Response**: HTTP 200 with empty body on success.
- **Example data**: Insert sample product vectors with metadata such as `category` (e.g., "electronics", "clothing", "books"), `price` (numeric), and `inStock` (boolean). Include a `description` field as non-filterable reference metadata.

### Step 6: Query vectors with metadata filter using ENHANCED mode

Call **QueryVectors** to perform a similarity search with a metadata filter. Because the index is in `ENHANCED` mode, the metadata filter is applied *before* the vector search, yielding higher recall on filtered queries.

- **Request parameters**:
  - `vectorBucketName` (string) — The vector bucket name.
  - `indexName` (string) — The vector index name.
  - `queryVector` (VectorData, required) — The query vector. Must have the same dimension as the index.
  - `topK` (integer, required) — The number of nearest neighbors to return. Minimum value: 1.
  - `filter` (JSON, optional) — A metadata filter expression. For example, filter to vectors where `category` equals `"electronics"` and `price` is less than 100.
  - `queryMode` (string, optional) — The mode for processing the query. Valid values: `CLASSIC`, `ENHANCED`. If not specified, uses the mode configured for the index.
    - `CLASSIC` — Applies metadata filters during the vector search. Cannot be specified for an `ENHANCED` index.
    - `ENHANCED` — Applies metadata filters before the vector search, providing higher recall.
  - `returnMetadata` (boolean, optional) — Whether to include metadata in the response. Default: `false`. Requires `s3vectors:GetVectors` permission.
  - `returnDistance` (boolean, optional) — Whether to include the computed distance in the response. Default: `false`.
  - `nextToken` (string, optional) — Pagination token from a previous response.
- **Response**:
  - `vectors` — Array of result objects, each containing:
    - `key` (string) — The vector key.
    - `distance` (number, optional) — The computed distance if `returnDistance` was `true`.
    - `metadata` (JSON, optional) — The vector metadata if `returnMetadata` was `true`.
  - `distanceMetric` — The distance metric used for the search.
  - `nextToken` — Pagination token if more results are available.
- **Permissions note**: When using `filter` or `returnMetadata`, both `s3vectors:QueryVectors` and `s3vectors:GetVectors` permissions are required.
- **Pagination**: If the response includes a `nextToken`, make additional calls passing the token to retrieve remaining results.

### Step 7: Upgrade an existing index to ENHANCED mode

Call **UpdateIndexMode** to change an existing vector index from `CLASSIC` to `ENHANCED` mode, enabling metadata prefiltering for that index.

- **Request parameters**:
  - `vectorBucketName` (string) — The name of the vector bucket containing the index.
  - `indexName` (string) — The name of the vector index to update. Alternatively, provide `indexArn`.
  - `indexMode` (string, required) — The new mode for the vector index. Valid values:
    - `CLASSIC` — Applies metadata filters during the vector search. Can only be set for indexes in vector buckets created before September 30, 2026.
    - `ENHANCED` — Applies metadata filters before the vector search. Can be set for any vector index.
- **Response**: HTTP 200 with an empty body on success.
- **Behavior**: This operation affects only the specified index. It does not change the bucket default or other indexes.

### Cleanup

1. Call **DeleteIndex** to delete the vector index.
   - **Request parameters**: `vectorBucketName` and `indexName` (or `indexArn`).
   - **Response**: HTTP 200 with empty body on success.
   - **Note**: All vectors in the index are permanently deleted.

2. Call **DeleteVectorBucket** to delete the vector bucket.
   - **Request parameters**: `vectorBucketName` (or `vectorBucketArn`).
   - **Response**: HTTP 200 with empty body on success.
   - **Prerequisite**: All vector indexes in the bucket must be deleted first.

### Outcome

After running this scenario, the user will have:

- Created a vector bucket and set its default index mode to `ENHANCED` for metadata prefiltering.
- Created a vector index that inherits the `ENHANCED` mode.
- Stored vectors with rich metadata (filterable and non-filterable keys).
- Performed similarity searches with metadata filters, leveraging the `ENHANCED` mode for higher recall on filtered queries.
- Demonstrated how to upgrade an existing index to `ENHANCED` mode using `UpdateIndexMode`.
- Cleaned up all created resources.

The key takeaway is that the `ENHANCED` index mode applies metadata filters *before* the vector search, which provides higher recall compared to the `CLASSIC` mode that applies filters *during* the search. This is particularly beneficial for queries with selective filters that significantly reduce the candidate set.

---

## Errors

| Action | Exception | Handling |
|--------|-----------|----------|
| CreateVectorBucket | ConflictException | The vector bucket name already exists. Choose a different name and retry. |
| PutVectorBucketDefaultIndexMode | NotFoundException | The specified vector bucket does not exist. Verify the bucket name or ARN and retry. |
| CreateIndex | ConflictException | The vector index name already exists within the bucket. Choose a different index name and retry. |
| GetIndex | NotFoundException | The specified vector index does not exist. Verify the bucket name and index name and retry. |
| PutVectors | ValidationException | The request is invalid, for example if vector dimensions do not match the index dimension. Check the field list in the error for specifics and correct the request. |
| QueryVectors | ValidationException | The request is invalid, for example if the query vector dimension does not match the index dimension or the queryMode is incompatible. Correct the input parameters and retry. |
| UpdateIndexMode | NotFoundException | The specified vector index does not exist. Verify the bucket name and index name or ARN and retry. |
| DeleteIndex | NotFoundException | The vector index does not exist or was already deleted. Verify the index exists before attempting deletion. |
| DeleteVectorBucket | NotFoundException | The vector bucket does not exist or was already deleted. Verify the bucket exists before attempting deletion. |

---

## Metadata

| Action/Scenario | Metadata File | Metadata Key |
|-----------------|--------------|--------------|
| S3 Vectors Hello | s3vectors_metadata.yaml | s3vectors_Hello |
| S3 Vectors Metadata Prefiltering Basics Scenario | s3vectors_metadata.yaml | s3vectors_MetadataPrefiltering |
| CreateVectorBucket | s3vectors_metadata.yaml | s3vectors_CreateVectorBucket |
| PutVectorBucketDefaultIndexMode | s3vectors_metadata.yaml | s3vectors_PutVectorBucketDefaultIndexMode |
| CreateIndex | s3vectors_metadata.yaml | s3vectors_CreateIndex |
| GetIndex | s3vectors_metadata.yaml | s3vectors_GetIndex |
| PutVectors | s3vectors_metadata.yaml | s3vectors_PutVectors |
| QueryVectors | s3vectors_metadata.yaml | s3vectors_QueryVectors |
| UpdateIndexMode | s3vectors_metadata.yaml | s3vectors_UpdateIndexMode |
| DeleteIndex | s3vectors_metadata.yaml | s3vectors_DeleteIndex |
| DeleteVectorBucket | s3vectors_metadata.yaml | s3vectors_DeleteVectorBucket |
