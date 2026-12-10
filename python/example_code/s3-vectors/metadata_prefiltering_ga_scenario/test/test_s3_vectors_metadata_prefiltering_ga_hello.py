# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

"""
Unit tests for s3_vectors_hello.py.
"""

from datetime import datetime, timezone

import boto3
from botocore.exceptions import ClientError
import pytest

from s3_vectors_hello import hello_s3_vectors

BUCKET_NAME = "test-vector-bucket"
BUCKET_ARN = "arn:aws:s3vectors:us-east-1:123456789012:bucket/test-vector-bucket"
CREATION_TIME = datetime(2026, 9, 30, 12, 0, 0, tzinfo=timezone.utc)


def make_bucket(name, arn=BUCKET_ARN):
    return {
        "vectorBucketName": name,
        "vectorBucketArn": arn,
        "creationTime": CREATION_TIME,
    }


def test_hello_lists_buckets(make_stubber, capsys):
    client = boto3.client("s3vectors")
    stubber = make_stubber(client)
    stubber.stub_list_vector_buckets([make_bucket(BUCKET_NAME)])

    hello_s3_vectors(client)

    out = capsys.readouterr().out
    assert "1 vector bucket(s)" in out
    assert BUCKET_NAME in out


def test_hello_no_buckets(make_stubber, capsys):
    client = boto3.client("s3vectors")
    stubber = make_stubber(client)
    stubber.stub_list_vector_buckets([])

    hello_s3_vectors(client)

    out = capsys.readouterr().out
    assert "0 vector bucket(s)" in out
    assert "No vector buckets found" in out


def test_hello_pagination(make_stubber, capsys):
    client = boto3.client("s3vectors")
    stubber = make_stubber(client)
    stubber.stub_list_vector_buckets([make_bucket("bucket-1")], next_token="token-2")
    stubber.stub_list_vector_buckets([make_bucket("bucket-2")], request_token="token-2")

    hello_s3_vectors(client)

    out = capsys.readouterr().out
    assert "2 vector bucket(s)" in out
    assert "bucket-1" in out and "bucket-2" in out


def test_hello_error(make_stubber):
    client = boto3.client("s3vectors")
    stubber = make_stubber(client)
    stubber.stub_list_vector_buckets([], error_code="AccessDeniedException")

    with pytest.raises(ClientError) as exc_info:
        hello_s3_vectors(client)
    assert exc_info.value.response["Error"]["Code"] == "AccessDeniedException"
