# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

"""
Unit tests for s3_vectors_wrapper.py.
"""

from datetime import datetime, timezone

import boto3
from botocore.exceptions import ClientError
import pytest

from s3_vectors_wrapper import S3VectorsWrapper

BUCKET_NAME = "test-vector-bucket-001"
BUCKET_ARN = "arn:aws:s3vectors:us-east-1:123456789012:bucket/test-vector-bucket-001"
INDEX_NAME = "test-index-001"
INDEX_ARN = f"{BUCKET_ARN}/index/{INDEX_NAME}"
DIMENSION = 4
DATA_TYPE = "float32"
DISTANCE_METRIC = "cosine"
VECTORS = [
    {
        "key": "product-001",
        "data": {"float32": [0.1, 0.2, 0.3, 0.4]},
        "metadata": {"category": "electronics", "price": 79.99, "inStock": True},
    },
    {
        "key": "product-002",
        "data": {"float32": [0.4, 0.3, 0.2, 0.1]},
        "metadata": {"category": "books", "price": 24.99, "inStock": False},
    },
]
QUERY_VECTOR = {"float32": [0.1, 0.2, 0.3, 0.4]}
FILTER = {"$and": [{"category": {"$eq": "electronics"}}, {"price": {"$lt": 100}}]}


@pytest.fixture
def wrapper_and_stubber(make_stubber):
    client = boto3.client("s3vectors")
    return S3VectorsWrapper(client), make_stubber(client)


def assert_error(exc_info, error_code):
    assert exc_info.value.response["Error"]["Code"] == error_code


@pytest.mark.parametrize("error_code", [None, "TestException", "ConflictException"])
def test_create_vector_bucket(wrapper_and_stubber, error_code):
    wrapper, stubber = wrapper_and_stubber
    stubber.stub_create_vector_bucket(BUCKET_NAME, BUCKET_ARN, error_code=error_code)

    if error_code is None:
        assert wrapper.create_vector_bucket(BUCKET_NAME) == BUCKET_ARN
    else:
        with pytest.raises(ClientError) as exc_info:
            wrapper.create_vector_bucket(BUCKET_NAME)
        assert_error(exc_info, error_code)


@pytest.mark.parametrize("error_code", [None, "TestException", "NotFoundException"])
def test_put_vector_bucket_default_index_mode(wrapper_and_stubber, error_code):
    wrapper, stubber = wrapper_and_stubber
    stubber.stub_put_vector_bucket_default_index_mode(
        BUCKET_NAME, "ENHANCED", error_code=error_code
    )

    if error_code is None:
        wrapper.put_vector_bucket_default_index_mode(BUCKET_NAME, "ENHANCED")
    else:
        with pytest.raises(ClientError) as exc_info:
            wrapper.put_vector_bucket_default_index_mode(BUCKET_NAME, "ENHANCED")
        assert_error(exc_info, error_code)


@pytest.mark.parametrize("error_code", [None, "TestException", "ConflictException"])
@pytest.mark.parametrize("non_filterable_keys", [None, ["description"]])
def test_create_index(wrapper_and_stubber, error_code, non_filterable_keys):
    wrapper, stubber = wrapper_and_stubber
    stubber.stub_create_index(
        BUCKET_NAME,
        INDEX_NAME,
        DATA_TYPE,
        DIMENSION,
        DISTANCE_METRIC,
        INDEX_ARN,
        non_filterable_metadata_keys=non_filterable_keys,
        error_code=error_code,
    )

    args = (BUCKET_NAME, INDEX_NAME, DATA_TYPE, DIMENSION, DISTANCE_METRIC)
    if error_code is None:
        result = wrapper.create_index(
            *args, non_filterable_metadata_keys=non_filterable_keys
        )
        assert result == INDEX_ARN
    else:
        with pytest.raises(ClientError) as exc_info:
            wrapper.create_index(
                *args, non_filterable_metadata_keys=non_filterable_keys
            )
        assert_error(exc_info, error_code)


@pytest.mark.parametrize("error_code", [None, "TestException", "NotFoundException"])
def test_get_index(wrapper_and_stubber, error_code):
    wrapper, stubber = wrapper_and_stubber
    index = {
        "vectorBucketName": BUCKET_NAME,
        "indexName": INDEX_NAME,
        "indexArn": INDEX_ARN,
        "creationTime": datetime(2026, 9, 30, tzinfo=timezone.utc),
        "dataType": DATA_TYPE,
        "dimension": DIMENSION,
        "distanceMetric": DISTANCE_METRIC,
        "indexMode": "ENHANCED",
    }
    stubber.stub_get_index(BUCKET_NAME, INDEX_NAME, index, error_code=error_code)

    if error_code is None:
        result = wrapper.get_index(BUCKET_NAME, INDEX_NAME)
        assert result["dimension"] == DIMENSION
        assert result["indexMode"] == "ENHANCED"
    else:
        with pytest.raises(ClientError) as exc_info:
            wrapper.get_index(BUCKET_NAME, INDEX_NAME)
        assert_error(exc_info, error_code)


@pytest.mark.parametrize("error_code", [None, "TestException", "ValidationException"])
def test_put_vectors(wrapper_and_stubber, error_code):
    wrapper, stubber = wrapper_and_stubber
    stubber.stub_put_vectors(BUCKET_NAME, INDEX_NAME, VECTORS, error_code=error_code)

    if error_code is None:
        wrapper.put_vectors(BUCKET_NAME, INDEX_NAME, VECTORS)
    else:
        with pytest.raises(ClientError) as exc_info:
            wrapper.put_vectors(BUCKET_NAME, INDEX_NAME, VECTORS)
        assert_error(exc_info, error_code)


@pytest.mark.parametrize("error_code", [None, "TestException", "ValidationException"])
def test_query_vectors(wrapper_and_stubber, error_code):
    wrapper, stubber = wrapper_and_stubber
    results = [
        {
            "key": "product-001",
            "distance": 0.05,
            "metadata": {"category": "electronics", "price": 79.99},
        }
    ]
    stubber.stub_query_vectors(
        BUCKET_NAME,
        INDEX_NAME,
        QUERY_VECTOR,
        5,
        results,
        filter_expression=FILTER,
        query_mode="ENHANCED",
        return_metadata=True,
        return_distance=True,
        error_code=error_code,
    )

    kwargs = dict(
        vector_bucket_name=BUCKET_NAME,
        index_name=INDEX_NAME,
        query_vector=QUERY_VECTOR,
        top_k=5,
        filter_expression=FILTER,
        query_mode="ENHANCED",
        return_metadata=True,
        return_distance=True,
    )
    if error_code is None:
        assert wrapper.query_vectors(**kwargs) == results
    else:
        with pytest.raises(ClientError) as exc_info:
            wrapper.query_vectors(**kwargs)
        assert_error(exc_info, error_code)


def test_query_vectors_without_optional_params(wrapper_and_stubber):
    wrapper, stubber = wrapper_and_stubber
    results = [{"key": "product-001"}]
    stubber.stub_query_vectors(BUCKET_NAME, INDEX_NAME, QUERY_VECTOR, 3, results)

    assert wrapper.query_vectors(BUCKET_NAME, INDEX_NAME, QUERY_VECTOR, 3) == results


def test_query_vectors_pagination(wrapper_and_stubber):
    wrapper, stubber = wrapper_and_stubber
    stubber.stub_query_vectors(
        BUCKET_NAME,
        INDEX_NAME,
        QUERY_VECTOR,
        10,
        [{"key": "product-001"}],
        next_token="token-2",
    )
    stubber.stub_query_vectors(
        BUCKET_NAME,
        INDEX_NAME,
        QUERY_VECTOR,
        10,
        [{"key": "product-002"}],
        request_token="token-2",
    )

    results = wrapper.query_vectors(BUCKET_NAME, INDEX_NAME, QUERY_VECTOR, 10)

    assert [r["key"] for r in results] == ["product-001", "product-002"]


@pytest.mark.parametrize("error_code", [None, "TestException", "NotFoundException"])
def test_update_index_mode(wrapper_and_stubber, error_code):
    wrapper, stubber = wrapper_and_stubber
    stubber.stub_update_index_mode(
        BUCKET_NAME, INDEX_NAME, "ENHANCED", error_code=error_code
    )

    if error_code is None:
        wrapper.update_index_mode(BUCKET_NAME, INDEX_NAME, "ENHANCED")
    else:
        with pytest.raises(ClientError) as exc_info:
            wrapper.update_index_mode(BUCKET_NAME, INDEX_NAME, "ENHANCED")
        assert_error(exc_info, error_code)


@pytest.mark.parametrize("error_code", [None, "TestException", "NotFoundException"])
def test_delete_index(wrapper_and_stubber, error_code):
    wrapper, stubber = wrapper_and_stubber
    stubber.stub_delete_index(BUCKET_NAME, INDEX_NAME, error_code=error_code)

    if error_code is None:
        wrapper.delete_index(BUCKET_NAME, INDEX_NAME)
    else:
        with pytest.raises(ClientError) as exc_info:
            wrapper.delete_index(BUCKET_NAME, INDEX_NAME)
        assert_error(exc_info, error_code)


@pytest.mark.parametrize("error_code", [None, "TestException", "NotFoundException"])
def test_delete_vector_bucket(wrapper_and_stubber, error_code):
    wrapper, stubber = wrapper_and_stubber
    stubber.stub_delete_vector_bucket(BUCKET_NAME, error_code=error_code)

    if error_code is None:
        wrapper.delete_vector_bucket(BUCKET_NAME)
    else:
        with pytest.raises(ClientError) as exc_info:
            wrapper.delete_vector_bucket(BUCKET_NAME)
        assert_error(exc_info, error_code)
