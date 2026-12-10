# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

"""
Unit tests for s3_vectors_metadata_prefiltering_scenario.py.
"""

from datetime import datetime, timezone

import boto3
from botocore.exceptions import ClientError
from botocore.stub import ANY
import pytest

import s3_vectors_metadata_prefiltering_scenario as scenario_module
from s3_vectors_metadata_prefiltering_scenario import (
    DATA_TYPE,
    DIMENSION,
    DISTANCE_METRIC,
    NON_FILTERABLE_KEYS,
    MetadataPrefilteringScenario,
    build_sample_vectors,
)
from s3_vectors_wrapper import S3VectorsWrapper

BUCKET_NAME = "test-vector-bucket"
BUCKET_ARN = "arn:aws:s3vectors:us-east-1:123456789012:bucket/test-vector-bucket"
INDEX_NAME = "test-index"
INDEX_ARN = f"{BUCKET_ARN}/index/{INDEX_NAME}"
FILTER = {"$and": [{"category": {"$eq": "electronics"}}, {"price": {"$lt": 100}}]}
INDEX = {
    "vectorBucketName": BUCKET_NAME,
    "indexName": INDEX_NAME,
    "indexArn": INDEX_ARN,
    "creationTime": datetime(2026, 9, 30, tzinfo=timezone.utc),
    "dimension": DIMENSION,
    "distanceMetric": DISTANCE_METRIC,
    "dataType": DATA_TYPE,
    "indexMode": "ENHANCED",
}
SAMPLE_VECTORS = [
    {
        "key": "product-001",
        "data": {"float32": [0.1] * DIMENSION},
        "metadata": {"category": "electronics", "price": 79.99},
    }
]


@pytest.fixture
def scenario_data(make_stubber, monkeypatch):
    monkeypatch.setattr(scenario_module, "build_sample_vectors", lambda: SAMPLE_VECTORS)
    client = boto3.client("s3vectors")
    stubber = make_stubber(client)
    scenario = MetadataPrefilteringScenario(S3VectorsWrapper(client))
    return scenario, stubber


def stub_cleanup(stubber):
    stubber.stub_delete_index(BUCKET_NAME, INDEX_NAME)
    stubber.stub_delete_vector_bucket(BUCKET_NAME)


def add_scenario_stubs(runner, stubber):
    runner.add(stubber.stub_create_vector_bucket, BUCKET_NAME, BUCKET_ARN)
    runner.add(
        stubber.stub_put_vector_bucket_default_index_mode, BUCKET_NAME, "ENHANCED"
    )
    runner.add(
        stubber.stub_create_index,
        BUCKET_NAME,
        INDEX_NAME,
        DATA_TYPE,
        DIMENSION,
        DISTANCE_METRIC,
        INDEX_ARN,
        non_filterable_metadata_keys=NON_FILTERABLE_KEYS,
    )
    runner.add(
        stubber.stub_get_index,
        BUCKET_NAME,
        INDEX_NAME,
        INDEX,
    )
    runner.add(stubber.stub_put_vectors, BUCKET_NAME, INDEX_NAME, SAMPLE_VECTORS)
    runner.add(
        stubber.stub_query_vectors,
        BUCKET_NAME,
        INDEX_NAME,
        ANY,
        5,
        [{"key": "product-001", "distance": 0.1, "metadata": {"price": 79.99}}],
        filter_expression=FILTER,
        return_metadata=True,
        return_distance=True,
    )
    runner.add(stubber.stub_update_index_mode, BUCKET_NAME, INDEX_NAME, "ENHANCED")


def test_build_sample_vectors_generates_new_data_each_call():
    first = build_sample_vectors()
    second = build_sample_vectors()
    assert len(first) == 5
    assert first[0]["data"]["float32"] != second[0]["data"]["float32"]
    assert all(len(v["data"]["float32"]) == DIMENSION for v in first)


def test_run_scenario_success(scenario_data, stub_runner, capsys):
    scenario, stubber = scenario_data
    with stub_runner(None, None) as runner:
        add_scenario_stubs(runner, stubber)
    stub_cleanup(stubber)

    scenario.run(BUCKET_NAME, INDEX_NAME)

    assert "Scenario complete." in capsys.readouterr().out


@pytest.mark.parametrize(
    "error_code, stop_on_method",
    [
        ("TestException", "stub_create_vector_bucket"),
        ("TestException", "stub_put_vector_bucket_default_index_mode"),
        ("TestException", "stub_create_index"),
        ("TestException", "stub_get_index"),
        ("TestException", "stub_put_vectors"),
        ("TestException", "stub_query_vectors"),
        ("TestException", "stub_update_index_mode"),
    ],
)
def test_run_scenario_error_cleans_up(
    scenario_data, stub_runner, error_code, stop_on_method
):
    scenario, stubber = scenario_data
    with stub_runner(error_code, stop_on_method) as runner:
        add_scenario_stubs(runner, stubber)
    stub_cleanup(stubber)

    with pytest.raises(ClientError) as exc_info:
        scenario.run(BUCKET_NAME, INDEX_NAME)

    assert exc_info.value.response["Error"]["Code"] == error_code


def test_run_scenario_cleanup_errors_are_not_raised(scenario_data, stub_runner):
    scenario, stubber = scenario_data
    with stub_runner(None, None) as runner:
        add_scenario_stubs(runner, stubber)
    stubber.stub_delete_index(BUCKET_NAME, INDEX_NAME, error_code="NotFoundException")
    stubber.stub_delete_vector_bucket(BUCKET_NAME, error_code="NotFoundException")

    scenario.run(BUCKET_NAME, INDEX_NAME)


def test_run_scenario_dimension_mismatch(scenario_data):
    scenario, stubber = scenario_data
    stubber.stub_create_vector_bucket(BUCKET_NAME, BUCKET_ARN)
    stubber.stub_put_vector_bucket_default_index_mode(BUCKET_NAME, "ENHANCED")
    stubber.stub_create_index(
        BUCKET_NAME,
        INDEX_NAME,
        DATA_TYPE,
        DIMENSION,
        DISTANCE_METRIC,
        INDEX_ARN,
        non_filterable_metadata_keys=NON_FILTERABLE_KEYS,
    )
    stubber.stub_get_index(
        BUCKET_NAME,
        INDEX_NAME,
        {**INDEX, "dimension": 1},
    )
    stub_cleanup(stubber)

    with pytest.raises(AssertionError):
        scenario.run(BUCKET_NAME, INDEX_NAME)
