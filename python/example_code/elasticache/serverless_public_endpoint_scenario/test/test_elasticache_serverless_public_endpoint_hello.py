# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

"""
Unit tests for the Hello ElastiCache example (elasticache_hello.py).

Uses botocore.stub.Stubber to stub every AWS call. No real AWS calls are made.

FIX: The hello program uses paginator.paginate(PaginationConfig={"PageSize": 10}),
which translates to MaxResults=10 in the actual DescribeServerlessCaches API call.
The stubs must expect {'MaxResults': 10} as the expected params, not {}.
"""

import pytest
import boto3
from botocore.stub import Stubber
from unittest.mock import patch

import elasticache_hello


ENDPOINT_ADDRESS = "my-cache-xxxxxx.public.serverless.use1.cache.amazonaws.com"
CACHE_ARN = "arn:aws:elasticache:us-east-1:123456789012:serverlesscache:my-cache"


class TestHelloElasticache:
    """Tests for the hello_elasticache function."""

    def test_hello_with_caches(self, capsys):
        """Test hello function when caches exist."""
        client = boto3.client("elasticache", region_name="us-east-1")
        stubber = Stubber(client)

        response = {
            "ServerlessCaches": [
                {
                    "ServerlessCacheName": "my-public-cache",
                    "Engine": "valkey",
                    "Status": "available",
                    "ConnectionType": "public",
                    "MajorEngineVersion": "9",
                    "FullEngineVersion": "9.0",
                    "Endpoint": {
                        "Address": ENDPOINT_ADDRESS,
                        "Port": 6379,
                    },
                    "ARN": CACHE_ARN,
                    "NetworkType": "ipv4",
                },
                {
                    "ServerlessCacheName": "my-vpc-cache",
                    "Engine": "valkey",
                    "Status": "available",
                    "ConnectionType": "vpc",
                    "MajorEngineVersion": "9",
                    "FullEngineVersion": "9.0",
                    "Endpoint": {
                        "Address": "my-vpc-cache-xxxxxx.serverless.use1.cache.amazonaws.com",
                        "Port": 6379,
                    },
                    "ARN": "arn:aws:elasticache:us-east-1:123456789012:serverlesscache:my-vpc-cache",
                    "NetworkType": "ipv4",
                },
            ],
        }

        # The paginator sends MaxResults=10 because of PaginationConfig PageSize=10.
        stubber.add_response(
            "describe_serverless_caches",
            response,
            expected_params={"MaxResults": 10},
        )

        with stubber:
            with patch.object(
                elasticache_hello.boto3,
                "client",
                return_value=client,
            ):
                elasticache_hello.hello_elasticache()

        captured = capsys.readouterr()
        assert "my-public-cache" in captured.out
        assert "my-vpc-cache" in captured.out
        assert "Total serverless caches found: 2" in captured.out

    def test_hello_no_caches(self, capsys):
        """Test hello function when no caches exist."""
        client = boto3.client("elasticache", region_name="us-east-1")
        stubber = Stubber(client)

        response = {
            "ServerlessCaches": [],
        }

        # The paginator sends MaxResults=10 because of PaginationConfig PageSize=10.
        stubber.add_response(
            "describe_serverless_caches",
            response,
            expected_params={"MaxResults": 10},
        )

        with stubber:
            with patch.object(
                elasticache_hello.boto3,
                "client",
                return_value=client,
            ):
                elasticache_hello.hello_elasticache()

        captured = capsys.readouterr()
        assert "No serverless caches found" in captured.out
        assert "Total serverless caches found: 0" in captured.out
