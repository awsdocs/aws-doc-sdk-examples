# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

"""
Unit tests for the ElastiCacheServerlessWrapper class.

Uses botocore.stub.Stubber to stub every AWS call. No real AWS calls are made.
"""

from unittest.mock import patch

import pytest
import boto3
from botocore.stub import Stubber
from botocore.exceptions import ClientError

from elasticache_serverless_public_endpoint_wrapper import ElastiCacheServerlessWrapper


CACHE_NAME = "test-public-valkey-cache"
CACHE_ARN = "arn:aws:elasticache:us-east-1:123456789012:serverlesscache:test-public-valkey-cache"
ENDPOINT_ADDRESS = "test-public-valkey-cache-xxxxxx.public.serverless.use1.cache.amazonaws.com"
ENDPOINT_PORT = 6379


def _make_serverless_cache_response(status="creating", connection_type="public"):
    """Helper to build a valid ServerlessCache response dict."""
    return {
        "ServerlessCacheName": CACHE_NAME,
        "Description": "Demo serverless cache with public endpoint",
        "Status": status,
        "Engine": "valkey",
        "MajorEngineVersion": "9",
        "FullEngineVersion": "9.0",
        "Endpoint": {
            "Address": ENDPOINT_ADDRESS,
            "Port": ENDPOINT_PORT,
        },
        "ARN": CACHE_ARN,
        "UserGroupId": "default.iam-user-group",
        "ConnectionType": connection_type,
        "NetworkType": "ipv4",
    }


class TestCreateServerlessCache:
    """Tests for create_serverless_cache."""

    def test_create_serverless_cache_success(self):
        """Test successful creation of a serverless cache."""
        client = boto3.client("elasticache", region_name="us-east-1")
        stubber = Stubber(client)

        expected_params = {
            "ServerlessCacheName": CACHE_NAME,
            "Engine": "valkey",
            "MajorEngineVersion": "9",
            "ConnectionType": "public",
            "UserGroupId": "default.iam-user-group",
            "Description": "Demo serverless cache with public endpoint",
        }
        response = {
            "ServerlessCache": _make_serverless_cache_response("creating"),
        }
        stubber.add_response("create_serverless_cache", response, expected_params)

        with stubber:
            wrapper = ElastiCacheServerlessWrapper(client)
            result = wrapper.create_serverless_cache(
                cache_name=CACHE_NAME,
                engine="valkey",
                major_engine_version="9",
                connection_type="public",
                user_group_id="default.iam-user-group",
                description="Demo serverless cache with public endpoint",
            )
            assert result["ServerlessCacheName"] == CACHE_NAME
            assert result["Status"] == "creating"
            assert result["ConnectionType"] == "public"

    def test_create_serverless_cache_already_exists(self):
        """Test error when cache already exists."""
        client = boto3.client("elasticache", region_name="us-east-1")
        stubber = Stubber(client)

        expected_params = {
            "ServerlessCacheName": CACHE_NAME,
            "Engine": "valkey",
        }
        stubber.add_client_error(
            "create_serverless_cache",
            service_error_code="ServerlessCacheAlreadyExistsFault",
            service_message="A cache with this name already exists.",
            expected_params=expected_params,
        )

        with stubber:
            wrapper = ElastiCacheServerlessWrapper(client)
            with pytest.raises(ClientError) as exc_info:
                wrapper.create_serverless_cache(
                    cache_name=CACHE_NAME,
                    engine="valkey",
                )
            assert (
                exc_info.value.response["Error"]["Code"]
                == "ServerlessCacheAlreadyExistsFault"
            )


class TestDescribeServerlessCache:
    """Tests for describe_serverless_cache."""

    def test_describe_serverless_cache_success(self):
        """Test successful describe of a serverless cache."""
        client = boto3.client("elasticache", region_name="us-east-1")
        stubber = Stubber(client)

        expected_params = {"ServerlessCacheName": CACHE_NAME}
        response = {
            "ServerlessCaches": [_make_serverless_cache_response("available")],
        }
        stubber.add_response(
            "describe_serverless_caches", response, expected_params
        )

        with stubber:
            wrapper = ElastiCacheServerlessWrapper(client)
            result = wrapper.describe_serverless_cache(CACHE_NAME)
            assert result["ServerlessCacheName"] == CACHE_NAME
            assert result["Status"] == "available"
            assert result["ConnectionType"] == "public"

    def test_describe_serverless_cache_not_found(self):
        """Test error when cache is not found."""
        client = boto3.client("elasticache", region_name="us-east-1")
        stubber = Stubber(client)

        expected_params = {"ServerlessCacheName": CACHE_NAME}
        stubber.add_client_error(
            "describe_serverless_caches",
            service_error_code="ServerlessCacheNotFoundFault",
            service_message="Cache not found.",
            expected_params=expected_params,
        )

        with stubber:
            wrapper = ElastiCacheServerlessWrapper(client)
            with pytest.raises(ClientError) as exc_info:
                wrapper.describe_serverless_cache(CACHE_NAME)
            assert (
                exc_info.value.response["Error"]["Code"]
                == "ServerlessCacheNotFoundFault"
            )


class TestDeleteServerlessCache:
    """Tests for delete_serverless_cache."""

    def test_delete_serverless_cache_success(self):
        """Test successful deletion of a serverless cache."""
        client = boto3.client("elasticache", region_name="us-east-1")
        stubber = Stubber(client)

        expected_params = {"ServerlessCacheName": CACHE_NAME}
        response = {
            "ServerlessCache": _make_serverless_cache_response("deleting"),
        }
        stubber.add_response(
            "delete_serverless_cache", response, expected_params
        )

        with stubber:
            wrapper = ElastiCacheServerlessWrapper(client)
            result = wrapper.delete_serverless_cache(CACHE_NAME)
            assert result["ServerlessCacheName"] == CACHE_NAME
            assert result["Status"] == "deleting"

    def test_delete_serverless_cache_invalid_state(self):
        """Test error when cache is in an invalid state for deletion."""
        client = boto3.client("elasticache", region_name="us-east-1")
        stubber = Stubber(client)

        expected_params = {"ServerlessCacheName": CACHE_NAME}
        stubber.add_client_error(
            "delete_serverless_cache",
            service_error_code="InvalidServerlessCacheStateFault",
            service_message="Cache is not in a deletable state.",
            expected_params=expected_params,
        )

        with stubber:
            wrapper = ElastiCacheServerlessWrapper(client)
            with pytest.raises(ClientError) as exc_info:
                wrapper.delete_serverless_cache(CACHE_NAME)
            assert (
                exc_info.value.response["Error"]["Code"]
                == "InvalidServerlessCacheStateFault"
            )


class TestWaitForCacheAvailable:
    """Tests for wait_for_cache_available."""

    @patch("elasticache_serverless_public_endpoint_wrapper.time.sleep")
    def test_wait_for_cache_available_success(self, mock_sleep):
        """Test waiting for cache to become available."""
        client = boto3.client("elasticache", region_name="us-east-1")
        stubber = Stubber(client)

        expected_params = {"ServerlessCacheName": CACHE_NAME}

        # First poll: creating
        stubber.add_response(
            "describe_serverless_caches",
            {"ServerlessCaches": [_make_serverless_cache_response("creating")]},
            expected_params,
        )
        # Second poll: available
        stubber.add_response(
            "describe_serverless_caches",
            {"ServerlessCaches": [_make_serverless_cache_response("available")]},
            expected_params,
        )

        with stubber:
            wrapper = ElastiCacheServerlessWrapper(client)
            result = wrapper.wait_for_cache_available(
                CACHE_NAME, max_wait_seconds=20, poll_interval=1
            )
            assert result["Status"] == "available"


class TestWaitForCacheDeleted:
    """Tests for wait_for_cache_deleted."""

    @patch("elasticache_serverless_public_endpoint_wrapper.time.sleep")
    def test_wait_for_cache_deleted_success(self, mock_sleep):
        """Test waiting for cache to be deleted."""
        client = boto3.client("elasticache", region_name="us-east-1")
        stubber = Stubber(client)

        expected_params = {"ServerlessCacheName": CACHE_NAME}

        # First poll: deleting
        stubber.add_response(
            "describe_serverless_caches",
            {"ServerlessCaches": [_make_serverless_cache_response("deleting")]},
            expected_params,
        )
        # Second poll: not found (deleted)
        stubber.add_client_error(
            "describe_serverless_caches",
            service_error_code="ServerlessCacheNotFoundFault",
            service_message="Cache not found.",
            expected_params=expected_params,
        )

        with stubber:
            wrapper = ElastiCacheServerlessWrapper(client)
            # Should return without error
            wrapper.wait_for_cache_deleted(
                CACHE_NAME, max_wait_seconds=20, poll_interval=1
            )

    @patch("elasticache_serverless_public_endpoint_wrapper.time.sleep")
    def test_wait_for_cache_deleted_empty_result(self, mock_sleep):
        """Test that an empty describe result is treated as deleted."""
        client = boto3.client("elasticache", region_name="us-east-1")
        stubber = Stubber(client)

        stubber.add_response(
            "describe_serverless_caches",
            {"ServerlessCaches": []},
            {"ServerlessCacheName": CACHE_NAME},
        )

        with stubber:
            wrapper = ElastiCacheServerlessWrapper(client)
            # Should return without raising TimeoutError
            wrapper.wait_for_cache_deleted(
                CACHE_NAME, max_wait_seconds=20, poll_interval=1
            )

    @patch("elasticache_serverless_public_endpoint_wrapper.time.sleep")
    def test_wait_for_cache_available_empty_result(self, mock_sleep):
        """Test that an empty describe result raises instead of waiting."""
        client = boto3.client("elasticache", region_name="us-east-1")
        stubber = Stubber(client)

        stubber.add_response(
            "describe_serverless_caches",
            {"ServerlessCaches": []},
            {"ServerlessCacheName": CACHE_NAME},
        )

        with stubber:
            wrapper = ElastiCacheServerlessWrapper(client)
            with pytest.raises(RuntimeError):
                wrapper.wait_for_cache_available(
                    CACHE_NAME, max_wait_seconds=20, poll_interval=1
                )
        mock_sleep.assert_not_called()
