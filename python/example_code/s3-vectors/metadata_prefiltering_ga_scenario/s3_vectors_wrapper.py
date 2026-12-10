# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

"""
Wrapper class for Amazon S3 Vectors operations, demonstrating the metadata
prefiltering capability (ENHANCED index mode).
"""

import logging
from typing import Any, Optional

import boto3
from botocore.exceptions import ClientError

logger = logging.getLogger(__name__)


# snippet-start:[python.example_code.s3vectors.S3VectorsWrapper.decl]
class S3VectorsWrapper:
    """Encapsulates Amazon S3 Vectors operations."""

    def __init__(self, s3vectors_client: boto3.client):
        """
        Initializes the S3VectorsWrapper with an S3 Vectors client.

        :param s3vectors_client: A Boto3 S3 Vectors client.
        """
        self.client = s3vectors_client

    @classmethod
    def from_client(cls) -> "S3VectorsWrapper":
        """Creates an S3VectorsWrapper using the default Boto3 client."""
        s3vectors_client = boto3.client("s3vectors")
        return cls(s3vectors_client)

    # snippet-end:[python.example_code.s3vectors.S3VectorsWrapper.decl]

    # snippet-start:[python.example_code.s3vectors.CreateVectorBucket]
    def create_vector_bucket(self, vector_bucket_name: str) -> str:
        """
        Creates a vector bucket in the current AWS Region.

        :param vector_bucket_name: The name of the vector bucket to create.
        :return: The ARN of the newly created vector bucket.
        :raises ClientError: If the bucket already exists (ConflictException) or
            another service error occurs.
        """
        try:
            response = self.client.create_vector_bucket(
                vectorBucketName=vector_bucket_name
            )
            vector_bucket_arn = response["vectorBucketArn"]
            logger.info("Created vector bucket '%s': %s", vector_bucket_name, vector_bucket_arn)
            return vector_bucket_arn
        except ClientError as err:
            if err.response["Error"]["Code"] == "ConflictException":
                logger.error(
                    "Vector bucket '%s' already exists. Choose a different name.",
                    vector_bucket_name,
                )
            else:
                logger.error(
                    "Error creating vector bucket '%s': %s",
                    vector_bucket_name,
                    err.response["Error"]["Message"],
                )
            raise

    # snippet-end:[python.example_code.s3vectors.CreateVectorBucket]

    # snippet-start:[python.example_code.s3vectors.PutVectorBucketDefaultIndexMode]
    def put_vector_bucket_default_index_mode(
        self, vector_bucket_name: str, default_index_mode: str
    ) -> None:
        """
        Updates the default index mode for a vector bucket.

        :param vector_bucket_name: The name of the vector bucket.
        :param default_index_mode: The default mode ('CLASSIC' or 'ENHANCED').
        :raises ClientError: If the bucket is not found (NotFoundException) or
            another service error occurs.
        """
        try:
            self.client.put_vector_bucket_default_index_mode(
                vectorBucketName=vector_bucket_name,
                defaultIndexMode=default_index_mode,
            )
            logger.info(
                "Set default index mode for bucket '%s' to '%s'.",
                vector_bucket_name,
                default_index_mode,
            )
        except ClientError as err:
            if err.response["Error"]["Code"] == "NotFoundException":
                logger.error(
                    "Vector bucket '%s' not found. Verify the name and retry.",
                    vector_bucket_name,
                )
            else:
                logger.error(
                    "Error setting default index mode: %s",
                    err.response["Error"]["Message"],
                )
            raise

    # snippet-end:[python.example_code.s3vectors.PutVectorBucketDefaultIndexMode]

    # snippet-start:[python.example_code.s3vectors.CreateIndex]
    def create_index(
        self,
        vector_bucket_name: str,
        index_name: str,
        data_type: str,
        dimension: int,
        distance_metric: str,
        non_filterable_metadata_keys: Optional[list] = None,
    ) -> str:
        """
        Creates a vector index within a vector bucket.

        :param vector_bucket_name: The name of the vector bucket.
        :param index_name: The name of the vector index.
        :param data_type: The data type for vectors (e.g., 'float32').
        :param dimension: The number of dimensions for vectors.
        :param distance_metric: The distance metric ('cosine' or 'euclidean').
        :param non_filterable_metadata_keys: Optional list of metadata keys that
            cannot be used as filters.
        :return: The ARN of the newly created vector index.
        :raises ClientError: If the index already exists (ConflictException) or
            another service error occurs.
        """
        try:
            params = dict(
                vectorBucketName=vector_bucket_name,
                indexName=index_name,
                dataType=data_type,
                dimension=dimension,
                distanceMetric=distance_metric,
            )
            if non_filterable_metadata_keys is not None:
                params["metadataConfiguration"] = {
                    "nonFilterableMetadataKeys": non_filterable_metadata_keys
                }
            response = self.client.create_index(**params)
            index_arn = response["indexArn"]
            logger.info(
                "Created index '%s' in bucket '%s': %s",
                index_name,
                vector_bucket_name,
                index_arn,
            )
            return index_arn
        except ClientError as err:
            if err.response["Error"]["Code"] == "ConflictException":
                logger.error(
                    "Index '%s' already exists in bucket '%s'. Choose a different name.",
                    index_name,
                    vector_bucket_name,
                )
            else:
                logger.error(
                    "Error creating index '%s': %s",
                    index_name,
                    err.response["Error"]["Message"],
                )
            raise

    # snippet-end:[python.example_code.s3vectors.CreateIndex]

    # snippet-start:[python.example_code.s3vectors.GetIndex]
    def get_index(self, vector_bucket_name: str, index_name: str) -> dict:
        """
        Returns the attributes of a vector index.

        :param vector_bucket_name: The name of the vector bucket.
        :param index_name: The name of the vector index.
        :return: A dict containing the index attributes.
        :raises ClientError: If the index is not found (NotFoundException) or
            another service error occurs.
        """
        try:
            response = self.client.get_index(
                vectorBucketName=vector_bucket_name,
                indexName=index_name,
            )
            index_info = response["index"]
            logger.info(
                "Got index '%s': dimension=%s, distanceMetric=%s, indexMode=%s",
                index_name,
                index_info.get("dimension"),
                index_info.get("distanceMetric"),
                index_info.get("indexMode"),
            )
            return index_info
        except ClientError as err:
            if err.response["Error"]["Code"] == "NotFoundException":
                logger.error(
                    "Index '%s' not found in bucket '%s'. Verify the names.",
                    index_name,
                    vector_bucket_name,
                )
            else:
                logger.error(
                    "Error getting index '%s': %s",
                    index_name,
                    err.response["Error"]["Message"],
                )
            raise

    # snippet-end:[python.example_code.s3vectors.GetIndex]

    # snippet-start:[python.example_code.s3vectors.PutVectors]
    def put_vectors(
        self,
        vector_bucket_name: str,
        index_name: str,
        vectors: list,
    ) -> None:
        """
        Adds one or more vectors (with optional metadata) to a vector index.

        :param vector_bucket_name: The name of the vector bucket.
        :param index_name: The name of the vector index.
        :param vectors: A list of vector dicts, each with 'key', 'data', and
            optional 'metadata'.
        :raises ClientError: If validation fails (ValidationException) or
            another service error occurs.
        """
        try:
            self.client.put_vectors(
                vectorBucketName=vector_bucket_name,
                indexName=index_name,
                vectors=vectors,
            )
            logger.info(
                "Put %d vector(s) into index '%s' in bucket '%s'.",
                len(vectors),
                index_name,
                vector_bucket_name,
            )
        except ClientError as err:
            if err.response["Error"]["Code"] == "ValidationException":
                logger.error(
                    "Validation error putting vectors: %s",
                    err.response["Error"]["Message"],
                )
            else:
                logger.error(
                    "Error putting vectors: %s",
                    err.response["Error"]["Message"],
                )
            raise

    # snippet-end:[python.example_code.s3vectors.PutVectors]

    # snippet-start:[python.example_code.s3vectors.QueryVectors]
    def query_vectors(
        self,
        vector_bucket_name: str,
        index_name: str,
        query_vector: dict,
        top_k: int,
        filter_expression: Optional[Any] = None,
        query_mode: Optional[str] = None,
        return_metadata: bool = False,
        return_distance: bool = False,
    ) -> list:
        """
        Performs a similarity search with optional metadata filtering.

        :param vector_bucket_name: The name of the vector bucket.
        :param index_name: The name of the vector index.
        :param query_vector: The query vector data (e.g., {'float32': [...]}).
        :param top_k: The number of nearest neighbors to return.
        :param filter_expression: Optional metadata filter expression.
        :param query_mode: Optional query mode ('CLASSIC' or 'ENHANCED').
        :param return_metadata: Whether to include metadata in results.
        :param return_distance: Whether to include distance in results.
        :return: A list of matching vector result dicts.
        :raises ClientError: If validation fails (ValidationException) or
            another service error occurs.
        """
        try:
            params = dict(
                vectorBucketName=vector_bucket_name,
                indexName=index_name,
                queryVector=query_vector,
                topK=top_k,
                returnMetadata=return_metadata,
                returnDistance=return_distance,
            )
            if filter_expression is not None:
                params["filter"] = filter_expression
            if query_mode is not None:
                params["queryMode"] = query_mode
            all_results = list()
            while True:
                response = self.client.query_vectors(**params)
                all_results.extend(response.get("vectors", list()))
                next_token = response.get("nextToken")
                if not next_token:
                    break
                params["nextToken"] = next_token
            logger.info(
                "Query returned %d result(s) from index '%s'.",
                len(all_results),
                index_name,
            )
            return all_results
        except ClientError as err:
            if err.response["Error"]["Code"] == "ValidationException":
                logger.error(
                    "Validation error querying vectors: %s",
                    err.response["Error"]["Message"],
                )
            else:
                logger.error(
                    "Error querying vectors: %s",
                    err.response["Error"]["Message"],
                )
            raise

    # snippet-end:[python.example_code.s3vectors.QueryVectors]

    # snippet-start:[python.example_code.s3vectors.UpdateIndexMode]
    def update_index_mode(
        self, vector_bucket_name: str, index_name: str, index_mode: str
    ) -> None:
        """
        Updates the mode of an existing vector index.

        :param vector_bucket_name: The name of the vector bucket.
        :param index_name: The name of the vector index.
        :param index_mode: The new mode ('CLASSIC' or 'ENHANCED').
        :raises ClientError: If the index is not found (NotFoundException) or
            another service error occurs.
        """
        try:
            self.client.update_index_mode(
                vectorBucketName=vector_bucket_name,
                indexName=index_name,
                indexMode=index_mode,
            )
            logger.info(
                "Updated index '%s' in bucket '%s' to mode '%s'.",
                index_name,
                vector_bucket_name,
                index_mode,
            )
        except ClientError as err:
            if err.response["Error"]["Code"] == "NotFoundException":
                logger.error(
                    "Index '%s' not found in bucket '%s'. Verify the names.",
                    index_name,
                    vector_bucket_name,
                )
            else:
                logger.error(
                    "Error updating index mode: %s",
                    err.response["Error"]["Message"],
                )
            raise

    # snippet-end:[python.example_code.s3vectors.UpdateIndexMode]

    # snippet-start:[python.example_code.s3vectors.DeleteIndex]
    def delete_index(self, vector_bucket_name: str, index_name: str) -> None:
        """
        Deletes a vector index.

        :param vector_bucket_name: The name of the vector bucket.
        :param index_name: The name of the vector index to delete.
        :raises ClientError: If the index is not found (NotFoundException) or
            another service error occurs.
        """
        try:
            self.client.delete_index(
                vectorBucketName=vector_bucket_name,
                indexName=index_name,
            )
            logger.info("Deleted index '%s' from bucket '%s'.", index_name, vector_bucket_name)
        except ClientError as err:
            if err.response["Error"]["Code"] == "NotFoundException":
                logger.error(
                    "Index '%s' not found in bucket '%s'. It may already be deleted.",
                    index_name,
                    vector_bucket_name,
                )
            else:
                logger.error(
                    "Error deleting index '%s': %s",
                    index_name,
                    err.response["Error"]["Message"],
                )
            raise

    # snippet-end:[python.example_code.s3vectors.DeleteIndex]

    # snippet-start:[python.example_code.s3vectors.DeleteVectorBucket]
    def delete_vector_bucket(self, vector_bucket_name: str) -> None:
        """
        Deletes a vector bucket. All indexes must be deleted first.

        :param vector_bucket_name: The name of the vector bucket to delete.
        :raises ClientError: If the bucket is not found (NotFoundException) or
            another service error occurs.
        """
        try:
            self.client.delete_vector_bucket(
                vectorBucketName=vector_bucket_name
            )
            logger.info("Deleted vector bucket '%s'.", vector_bucket_name)
        except ClientError as err:
            if err.response["Error"]["Code"] == "NotFoundException":
                logger.error(
                    "Vector bucket '%s' not found. It may already be deleted.",
                    vector_bucket_name,
                )
            else:
                logger.error(
                    "Error deleting vector bucket '%s': %s",
                    vector_bucket_name,
                    err.response["Error"]["Message"],
                )
            raise

    # snippet-end:[python.example_code.s3vectors.DeleteVectorBucket]

    def list_vector_buckets(self, max_results: Optional[int] = None) -> list:
        """
        Lists all vector buckets owned by the caller.

        :param max_results: Maximum number of buckets per page.
        :return: A list of vector bucket summary dicts.
        :raises ClientError: If access is denied or another service error occurs.
        """
        try:
            params = dict()
            if max_results is not None:
                params["maxResults"] = max_results
            all_buckets = list()
            while True:
                response = self.client.list_vector_buckets(**params)
                all_buckets.extend(response.get("vectorBuckets", list()))
                next_token = response.get("nextToken")
                if not next_token:
                    break
                params["nextToken"] = next_token
            logger.info("Listed %d vector bucket(s).", len(all_buckets))
            return all_buckets
        except ClientError as err:
            logger.error(
                "Error listing vector buckets: %s",
                err.response["Error"]["Message"],
            )
            raise
