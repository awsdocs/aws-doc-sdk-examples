# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

"""
Unit tests for S3VectorsWrapper using botocore.stub.Stubber.
Tests every wrapper method with a success case and an error case.
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from datetime import datetime, timezone

import boto3
import pytest
from botocore.stub import Stubber

from s3_vectors_wrapper import S3VectorsWrapper

# ---------------------------------------------------------------------------
# Shared fixture values that satisfy service-model constraints
# ---------------------------------------------------------------------------
VECTOR_BUCKET_NAME = "test-vector-bucket-001"
VECTOR_BUCKET_ARN = "arn:aws:s3vectors:us-east-1:123456789012:vector-bucket/test-vector-bucket-001"
INDEX_NAME = "test-index-001"
INDEX_ARN = "arn:aws:s3vectors:us-east-1:123456789012:vector-bucket/test-vector-bucket-001/index/test-index-001"
DIMENSION = 384
DATA_TYPE = "float32"
DISTANCE_METRIC = "cosine"
CREATION_TIME = datetime(2026, 9, 30, 12, 0, 0, tzinfo=timezone.utc)


@pytest.fixture
def wrapper_and_stubber():
    """Creates an S3VectorsWrapper with a Stubber attached."""
    client = boto3.client("s3vectors", region_name="us-east-1")
    stubber = Stubber(client)
    wrapper = S3VectorsWrapper(client)
    stubber.activate()
    yield wrapper, stubber
    stubber.deactivate()


# ===================================================================
# CreateVectorBucket
# ===================================================================
class TestCreateVectorBucket:
    def test_success(self, wrapper_and_stubber):
        wrapper, stubber = wrapper_and_stubber
        stubber.add_response(
            "create_vector_bucket",
            {"vectorBucketArn": VECTOR_BUCKET_ARN},
            {"vectorBucketName": VECTOR_BUCKET_NAME},
        )
        result = wrapper.create_vector_bucket(VECTOR_BUCKET_NAME)
        assert result == VECTOR_BUCKET_ARN
        stubber.assert_no_pending_responses()

    def test_conflict_error(self, wrapper_and_stubber):
        wrapper, stubber = wrapper_and_stubber
        stubber.add_client_error(
            "create_vector_bucket",
            service_error_code="ConflictException",
            service_message="Bucket already exists.",
            expected_params={"vectorBucketName": VECTOR_BUCKET_NAME},
        )
        with pytest.raises(Exception) as exc_info:
            wrapper.create_vector_bucket(VECTOR_BUCKET_NAME)
        assert "ConflictException" in str(exc_info.value) or exc_info.value.response["Error"]["Code"] == "ConflictException"


# ===================================================================
# PutVectorBucketDefaultIndexMode
# ===================================================================
class TestPutVectorBucketDefaultIndexMode:
    def test_success(self, wrapper_and_stubber):
        wrapper, stubber = wrapper_and_stubber
        stubber.add_response(
            "put_vector_bucket_default_index_mode",
            {},
            {
                "vectorBucketName": VECTOR_BUCKET_NAME,
                "defaultIndexMode": "ENHANCED",
            },
        )
        wrapper.put_vector_bucket_default_index_mode(VECTOR_BUCKET_NAME, "ENHANCED")
        stubber.assert_no_pending_responses()

    def test_not_found_error(self, wrapper_and_stubber):
        wrapper, stubber = wrapper_and_stubber
        stubber.add_client_error(
            "put_vector_bucket_default_index_mode",
            service_error_code="NotFoundException",
            service_message="Bucket not found.",
            expected_params={
                "vectorBucketName": VECTOR_BUCKET_NAME,
                "defaultIndexMode": "ENHANCED",
            },
        )
        with pytest.raises(Exception) as exc_info:
            wrapper.put_vector_bucket_default_index_mode(VECTOR_BUCKET_NAME, "ENHANCED")
        assert exc_info.value.response["Error"]["Code"] == "NotFoundException"


# ===================================================================
# CreateIndex
# ===================================================================
class TestCreateIndex:
    def test_success(self, wrapper_and_stubber):
        wrapper, stubber = wrapper_and_stubber
        stubber.add_response(
            "create_index",
            {"indexArn": INDEX_ARN},
            {
                "vectorBucketName": VECTOR_BUCKET_NAME,
                "indexName": INDEX_NAME,
                "dataType": DATA_TYPE,
                "dimension": DIMENSION,
                "distanceMetric": DISTANCE_METRIC,
                "metadataConfiguration": {
                    "nonFilterableMetadataKeys": ["description"]
                },
            },
        )
        result = wrapper.create_index(
            vector_bucket_name=VECTOR_BUCKET_NAME,
            index_name=INDEX_NAME,
            data_type=DATA_TYPE,
            dimension=DIMENSION,
            distance_metric=DISTANCE_METRIC,
            non_filterable_metadata_keys=["description"],
        )
        assert result == INDEX_ARN
        stubber.assert_no_pending_responses()

    def test_success_no_metadata_config(self, wrapper_and_stubber):
        wrapper, stubber = wrapper_and_stubber
        stubber.add_response(
            "create_index",
            {"indexArn": INDEX_ARN},
            {
                "vectorBucketName": VECTOR_BUCKET_NAME,
                "indexName": INDEX_NAME,
                "dataType": DATA_TYPE,
                "dimension": DIMENSION,
                "distanceMetric": DISTANCE_METRIC,
            },
        )
        result = wrapper.create_index(
            vector_bucket_name=VECTOR_BUCKET_NAME,
            index_name=INDEX_NAME,
            data_type=DATA_TYPE,
            dimension=DIMENSION,
            distance_metric=DISTANCE_METRIC,
        )
        assert result == INDEX_ARN
        stubber.assert_no_pending_responses()

    def test_conflict_error(self, wrapper_and_stubber):
        wrapper, stubber = wrapper_and_stubber
        stubber.add_client_error(
            "create_index",
            service_error_code="ConflictException",
            service_message="Index already exists.",
            expected_params={
                "vectorBucketName": VECTOR_BUCKET_NAME,
                "indexName": INDEX_NAME,
                "dataType": DATA_TYPE,
                "dimension": DIMENSION,
                "distanceMetric": DISTANCE_METRIC,
            },
        )
        with pytest.raises(Exception) as exc_info:
            wrapper.create_index(
                vector_bucket_name=VECTOR_BUCKET_NAME,
                index_name=INDEX_NAME,
                data_type=DATA_TYPE,
                dimension=DIMENSION,
                distance_metric=DISTANCE_METRIC,
            )
        assert exc_info.value.response["Error"]["Code"] == "ConflictException"


# ===================================================================
# GetIndex
# ===================================================================
class TestGetIndex:
    def test_success(self, wrapper_and_stubber):
        wrapper, stubber = wrapper_and_stubber
        index_response = {
            "index": {
                "vectorBucketName": VECTOR_BUCKET_NAME,
                "indexName": INDEX_NAME,
                "indexArn": INDEX_ARN,
                "creationTime": CREATION_TIME,
                "dataType": DATA_TYPE,
                "dimension": DIMENSION,
                "distanceMetric": DISTANCE_METRIC,
                "metadataConfiguration": {
                    "nonFilterableMetadataKeys": ["description"],
                },
                "encryptionConfiguration": {"sseType": "AES256"},
                "indexMode": "ENHANCED",
            }
        }
        stubber.add_response(
            "get_index",
            index_response,
            {
                "vectorBucketName": VECTOR_BUCKET_NAME,
                "indexName": INDEX_NAME,
            },
        )
        result = wrapper.get_index(VECTOR_BUCKET_NAME, INDEX_NAME)
        assert result["dimension"] == DIMENSION
        assert result["distanceMetric"] == DISTANCE_METRIC
        assert result["indexMode"] == "ENHANCED"
        stubber.assert_no_pending_responses()

    def test_not_found_error(self, wrapper_and_stubber):
        wrapper, stubber = wrapper_and_stubber
        stubber.add_client_error(
            "get_index",
            service_error_code="NotFoundException",
            service_message="Index not found.",
            expected_params={
                "vectorBucketName": VECTOR_BUCKET_NAME,
                "indexName": INDEX_NAME,
            },
        )
        with pytest.raises(Exception) as exc_info:
            wrapper.get_index(VECTOR_BUCKET_NAME, INDEX_NAME)
        assert exc_info.value.response["Error"]["Code"] == "NotFoundException"


# ===================================================================
# PutVectors
# ===================================================================
class TestPutVectors:
    def _make_vectors(self):
        return [
            {
                "key": "vec-001",
                "data": {"float32": [0.1] * DIMENSION},
                "metadata": {"category": "electronics", "price": 50},
            }
        ]

    def test_success(self, wrapper_and_stubber):
        wrapper, stubber = wrapper_and_stubber
        vectors = self._make_vectors()
        stubber.add_response(
            "put_vectors",
            {},
            {
                "vectorBucketName": VECTOR_BUCKET_NAME,
                "indexName": INDEX_NAME,
                "vectors": vectors,
            },
        )
        wrapper.put_vectors(VECTOR_BUCKET_NAME, INDEX_NAME, vectors)
        stubber.assert_no_pending_responses()

    def test_validation_error(self, wrapper_and_stubber):
        wrapper, stubber = wrapper_and_stubber
        vectors = self._make_vectors()
        stubber.add_client_error(
            "put_vectors",
            service_error_code="ValidationException",
            service_message="Dimension mismatch.",
            expected_params={
                "vectorBucketName": VECTOR_BUCKET_NAME,
                "indexName": INDEX_NAME,
                "vectors": vectors,
            },
        )
        with pytest.raises(Exception) as exc_info:
            wrapper.put_vectors(VECTOR_BUCKET_NAME, INDEX_NAME, vectors)
        assert exc_info.value.response["Error"]["Code"] == "ValidationException"


# ===================================================================
# QueryVectors
# ===================================================================
class TestQueryVectors:
    QUERY_VECTOR = {"float32": [0.5] * DIMENSION}

    def test_success(self, wrapper_and_stubber):
        wrapper, stubber = wrapper_and_stubber
        stubber.add_response(
            "query_vectors",
            {
                "vectors": [
                    {"key": "vec-001", "distance": 0.123},
                ],
                "distanceMetric": DISTANCE_METRIC,
            },
            {
                "vectorBucketName": VECTOR_BUCKET_NAME,
                "indexName": INDEX_NAME,
                "queryVector": self.QUERY_VECTOR,
                "topK": 5,
                "returnMetadata": True,
                "returnDistance": True,
            },
        )
        results = wrapper.query_vectors(
            vector_bucket_name=VECTOR_BUCKET_NAME,
            index_name=INDEX_NAME,
            query_vector=self.QUERY_VECTOR,
            top_k=5,
            return_metadata=True,
            return_distance=True,
        )
        assert len(results) == 1
        assert results[0]["key"] == "vec-001"
        stubber.assert_no_pending_responses()

    def test_with_filter_and_query_mode(self, wrapper_and_stubber):
        wrapper, stubber = wrapper_and_stubber
        filter_expr = {"category": {"$eq": "electronics"}}
        stubber.add_response(
            "query_vectors",
            {
                "vectors": [{"key": "vec-002", "distance": 0.456}],
                "distanceMetric": DISTANCE_METRIC,
            },
            {
                "vectorBucketName": VECTOR_BUCKET_NAME,
                "indexName": INDEX_NAME,
                "queryVector": self.QUERY_VECTOR,
                "topK": 3,
                "returnMetadata": False,
                "returnDistance": False,
                "filter": filter_expr,
                "queryMode": "ENHANCED",
            },
        )
        results = wrapper.query_vectors(
            vector_bucket_name=VECTOR_BUCKET_NAME,
            index_name=INDEX_NAME,
            query_vector=self.QUERY_VECTOR,
            top_k=3,
            filter_expression=filter_expr,
            query_mode="ENHANCED",
        )
        assert len(results) == 1
        stubber.assert_no_pending_responses()

    def test_validation_error(self, wrapper_and_stubber):
        wrapper, stubber = wrapper_and_stubber
        stubber.add_client_error(
            "query_vectors",
            service_error_code="ValidationException",
            service_message="Query vector dimension mismatch.",
            expected_params={
                "vectorBucketName": VECTOR_BUCKET_NAME,
                "indexName": INDEX_NAME,
                "queryVector": self.QUERY_VECTOR,
                "topK": 5,
                "returnMetadata": False,
                "returnDistance": False,
            },
        )
        with pytest.raises(Exception) as exc_info:
            wrapper.query_vectors(
                vector_bucket_name=VECTOR_BUCKET_NAME,
                index_name=INDEX_NAME,
                query_vector=self.QUERY_VECTOR,
                top_k=5,
            )
        assert exc_info.value.response["Error"]["Code"] == "ValidationException"


# ===================================================================
# UpdateIndexMode
# ===================================================================
class TestUpdateIndexMode:
    def test_success(self, wrapper_and_stubber):
        wrapper, stubber = wrapper_and_stubber
        stubber.add_response(
            "update_index_mode",
            {},
            {
                "vectorBucketName": VECTOR_BUCKET_NAME,
                "indexName": INDEX_NAME,
                "indexMode": "ENHANCED",
            },
        )
        wrapper.update_index_mode(VECTOR_BUCKET_NAME, INDEX_NAME, "ENHANCED")
        stubber.assert_no_pending_responses()

    def test_not_found_error(self, wrapper_and_stubber):
        wrapper, stubber = wrapper_and_stubber
        stubber.add_client_error(
            "update_index_mode",
            service_error_code="NotFoundException",
            service_message="Index not found.",
            expected_params={
                "vectorBucketName": VECTOR_BUCKET_NAME,
                "indexName": INDEX_NAME,
                "indexMode": "ENHANCED",
            },
        )
        with pytest.raises(Exception) as exc_info:
            wrapper.update_index_mode(VECTOR_BUCKET_NAME, INDEX_NAME, "ENHANCED")
        assert exc_info.value.response["Error"]["Code"] == "NotFoundException"


# ===================================================================
# DeleteIndex
# ===================================================================
class TestDeleteIndex:
    def test_success(self, wrapper_and_stubber):
        wrapper, stubber = wrapper_and_stubber
        stubber.add_response(
            "delete_index",
            {},
            {
                "vectorBucketName": VECTOR_BUCKET_NAME,
                "indexName": INDEX_NAME,
            },
        )
        wrapper.delete_index(VECTOR_BUCKET_NAME, INDEX_NAME)
        stubber.assert_no_pending_responses()

    def test_not_found_error(self, wrapper_and_stubber):
        wrapper, stubber = wrapper_and_stubber
        stubber.add_client_error(
            "delete_index",
            service_error_code="NotFoundException",
            service_message="Index not found.",
            expected_params={
                "vectorBucketName": VECTOR_BUCKET_NAME,
                "indexName": INDEX_NAME,
            },
        )
        with pytest.raises(Exception) as exc_info:
            wrapper.delete_index(VECTOR_BUCKET_NAME, INDEX_NAME)
        assert exc_info.value.response["Error"]["Code"] == "NotFoundException"


# ===================================================================
# DeleteVectorBucket
# ===================================================================
class TestDeleteVectorBucket:
    def test_success(self, wrapper_and_stubber):
        wrapper, stubber = wrapper_and_stubber
        stubber.add_response(
            "delete_vector_bucket",
            {},
            {"vectorBucketName": VECTOR_BUCKET_NAME},
        )
        wrapper.delete_vector_bucket(VECTOR_BUCKET_NAME)
        stubber.assert_no_pending_responses()

    def test_not_found_error(self, wrapper_and_stubber):
        wrapper, stubber = wrapper_and_stubber
        stubber.add_client_error(
            "delete_vector_bucket",
            service_error_code="NotFoundException",
            service_message="Bucket not found.",
            expected_params={"vectorBucketName": VECTOR_BUCKET_NAME},
        )
        with pytest.raises(Exception) as exc_info:
            wrapper.delete_vector_bucket(VECTOR_BUCKET_NAME)
        assert exc_info.value.response["Error"]["Code"] == "NotFoundException"


# ===================================================================
# ListVectorBuckets (used by wrapper but no snippet tag — helper)
# ===================================================================
class TestListVectorBuckets:
    def test_success(self, wrapper_and_stubber):
        wrapper, stubber = wrapper_and_stubber
        stubber.add_response(
            "list_vector_buckets",
            {
                "vectorBuckets": [
                    {
                        "vectorBucketName": VECTOR_BUCKET_NAME,
                        "vectorBucketArn": VECTOR_BUCKET_ARN,
                        "creationTime": CREATION_TIME,
                    }
                ],
            },
            {},
        )
        result = wrapper.list_vector_buckets()
        assert len(result) == 1
        assert result[0]["vectorBucketName"] == VECTOR_BUCKET_NAME
        stubber.assert_no_pending_responses()

    def test_success_with_pagination(self, wrapper_and_stubber):
        wrapper, stubber = wrapper_and_stubber
        # Page 1
        stubber.add_response(
            "list_vector_buckets",
            {
                "vectorBuckets": [
                    {
                        "vectorBucketName": "bucket-page-1",
                        "vectorBucketArn": VECTOR_BUCKET_ARN,
                        "creationTime": CREATION_TIME,
                    }
                ],
                "nextToken": "token-page-2",
            },
            {},
        )
        # Page 2
        stubber.add_response(
            "list_vector_buckets",
            {
                "vectorBuckets": [
                    {
                        "vectorBucketName": "bucket-page-2",
                        "vectorBucketArn": VECTOR_BUCKET_ARN,
                        "creationTime": CREATION_TIME,
                    }
                ],
            },
            {"nextToken": "token-page-2"},
        )
        result = wrapper.list_vector_buckets()
        assert len(result) == 2
        stubber.assert_no_pending_responses()

    def test_error(self, wrapper_and_stubber):
        wrapper, stubber = wrapper_and_stubber
        stubber.add_client_error(
            "list_vector_buckets",
            service_error_code="AccessDeniedException",
            service_message="Access denied.",
            expected_params={},
        )
        with pytest.raises(Exception) as exc_info:
            wrapper.list_vector_buckets()
        assert exc_info.value.response["Error"]["Code"] == "AccessDeniedException"
