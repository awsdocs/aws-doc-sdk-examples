# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

"""
Unit tests for the Hello S3 Vectors program using botocore.stub.Stubber.
Every AWS call is stubbed.
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from datetime import datetime, timezone
from unittest.mock import patch

import boto3
import pytest
from botocore.stub import Stubber

VECTOR_BUCKET_NAME = "my-test-bucket"
VECTOR_BUCKET_ARN = "arn:aws:s3vectors:us-east-1:123456789012:vector-bucket/my-test-bucket"
CREATION_TIME = datetime(2026, 9, 30, 12, 0, 0, tzinfo=timezone.utc)


class TestHelloS3Vectors:
    def test_hello_lists_buckets(self, capsys):
        """Test that hello_s3_vectors lists buckets successfully."""
        client = boto3.client("s3vectors", region_name="us-east-1")
        stubber = Stubber(client)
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
        stubber.activate()

        with patch("s3_vectors_hello.boto3") as mock_boto3:
            mock_boto3.client.return_value = client
            from s3_vectors_hello import hello_s3_vectors

            hello_s3_vectors()

        captured = capsys.readouterr()
        assert "1 vector bucket(s)" in captured.out
        assert VECTOR_BUCKET_NAME in captured.out
        stubber.assert_no_pending_responses()
        stubber.deactivate()

    def test_hello_no_buckets(self, capsys):
        """Test hello_s3_vectors output when no buckets exist."""
        client = boto3.client("s3vectors", region_name="us-east-1")
        stubber = Stubber(client)
        stubber.add_response(
            "list_vector_buckets",
            {"vectorBuckets": []},
            {},
        )
        stubber.activate()

        with patch("s3_vectors_hello.boto3") as mock_boto3:
            mock_boto3.client.return_value = client
            from s3_vectors_hello import hello_s3_vectors

            hello_s3_vectors()

        captured = capsys.readouterr()
        assert "0 vector bucket(s)" in captured.out
        assert "No vector buckets found" in captured.out
        stubber.assert_no_pending_responses()
        stubber.deactivate()

    def test_hello_access_denied(self):
        """Test that hello_s3_vectors raises on access denial."""
        client = boto3.client("s3vectors", region_name="us-east-1")
        stubber = Stubber(client)
        stubber.add_client_error(
            "list_vector_buckets",
            service_error_code="AccessDeniedException",
            service_message="Access denied.",
            expected_params={},
        )
        stubber.activate()

        with patch("s3_vectors_hello.boto3") as mock_boto3:
            mock_boto3.client.return_value = client
            from s3_vectors_hello import hello_s3_vectors

            with pytest.raises(Exception) as exc_info:
                hello_s3_vectors()
            assert exc_info.value.response["Error"]["Code"] == "AccessDeniedException"

        stubber.assert_no_pending_responses()
        stubber.deactivate()
