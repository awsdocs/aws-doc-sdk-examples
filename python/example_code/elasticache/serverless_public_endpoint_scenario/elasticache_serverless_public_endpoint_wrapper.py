# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

"""
Amazon ElastiCache Serverless wrapper class for the Public Endpoint scenario.

This module provides a wrapper class for ElastiCache Serverless operations,
including creating, describing, and deleting serverless caches with public
endpoint support.
"""

import logging
import time
from typing import Optional

import boto3
from botocore.client import BaseClient
from botocore.exceptions import ClientError

logger = logging.getLogger(__name__)


# snippet-start:[python.example_code.elasticache.ElastiCacheServerlessWrapper.decl]
class ElastiCacheServerlessWrapper:
    """Encapsulates Amazon ElastiCache Serverless operations."""

    def __init__(self, elasticache_client: BaseClient):
        """
        Initializes the ElastiCacheServerlessWrapper with an ElastiCache client.

        :param elasticache_client: A Boto3 ElastiCache client.
        """
        self.client = elasticache_client

    @classmethod
    def from_client(cls) -> "ElastiCacheServerlessWrapper":
        """
        Creates an ElastiCacheServerlessWrapper instance with a default client.

        :return: An instance of ElastiCacheServerlessWrapper.
        """
        elasticache_client = boto3.client("elasticache")
        return cls(elasticache_client)

    # snippet-end:[python.example_code.elasticache.ElastiCacheServerlessWrapper.decl]

    # snippet-start:[python.example_code.elasticache.CreateServerlessCache]
    def create_serverless_cache(
        self,
        cache_name: str,
        engine: str,
        major_engine_version: Optional[str] = None,
        connection_type: Optional[str] = None,
        user_group_id: Optional[str] = None,
        description: Optional[str] = None,
    ) -> dict:
        """
        Creates a serverless cache with the specified configuration.

        :param cache_name: The name of the serverless cache to create.
        :param engine: The cache engine (e.g., 'valkey').
        :param major_engine_version: The major engine version (e.g., '9').
        :param connection_type: The connection type ('public' or 'vpc').
        :param user_group_id: The user group identifier for authentication.
        :param description: An optional description for the cache.
        :return: A dictionary containing the created serverless cache details.
        """
        try:
            params = dict()
            params["ServerlessCacheName"] = cache_name
            params["Engine"] = engine
            if major_engine_version is not None:
                params["MajorEngineVersion"] = major_engine_version
            if connection_type is not None:
                params["ConnectionType"] = connection_type
            if user_group_id is not None:
                params["UserGroupId"] = user_group_id
            if description is not None:
                params["Description"] = description

            response = self.client.create_serverless_cache(**params)
            cache = response["ServerlessCache"]
            logger.info("Created serverless cache '%s'.", cache_name)
            return cache
        except ClientError as err:
            if err.response["Error"]["Code"] == "ServerlessCacheAlreadyExistsFault":
                logger.error(
                    "A serverless cache named '%s' already exists.", cache_name
                )
            else:
                logger.error(
                    "Couldn't create serverless cache '%s'. Here's why: %s: %s",
                    cache_name,
                    err.response["Error"]["Code"],
                    err.response["Error"]["Message"],
                )
            raise

    # snippet-end:[python.example_code.elasticache.CreateServerlessCache]

    # snippet-start:[python.example_code.elasticache.DescribeServerlessCaches]
    def describe_serverless_cache(self, cache_name: str) -> dict:
        """
        Describes a specific serverless cache by name.

        :param cache_name: The name of the serverless cache to describe.
        :return: A dictionary containing the serverless cache details.
        """
        try:
            response = self.client.describe_serverless_caches(
                ServerlessCacheName=cache_name
            )
            caches = response.get("ServerlessCaches", list())
            if caches:
                logger.info("Described serverless cache '%s'.", cache_name)
                return caches[0]
            else:
                logger.info("No serverless cache found with name '%s'.", cache_name)
                return dict()
        except ClientError as err:
            if err.response["Error"]["Code"] == "ServerlessCacheNotFoundFault":
                logger.info("Serverless cache '%s' was not found.", cache_name)
            else:
                logger.error(
                    "Couldn't describe serverless cache '%s'. Here's why: %s: %s",
                    cache_name,
                    err.response["Error"]["Code"],
                    err.response["Error"]["Message"],
                )
            raise

    # snippet-end:[python.example_code.elasticache.DescribeServerlessCaches]

    # snippet-start:[python.example_code.elasticache.DeleteServerlessCache]
    def delete_serverless_cache(self, cache_name: str) -> dict:
        """
        Deletes a serverless cache by name.

        :param cache_name: The name of the serverless cache to delete.
        :return: A dictionary containing the deleted serverless cache details.
        """
        try:
            response = self.client.delete_serverless_cache(
                ServerlessCacheName=cache_name
            )
            cache = response["ServerlessCache"]
            logger.info("Deleted serverless cache '%s'.", cache_name)
            return cache
        except ClientError as err:
            if err.response["Error"]["Code"] == "InvalidServerlessCacheStateFault":
                logger.error(
                    "Serverless cache '%s' is not in a valid state for deletion.",
                    cache_name,
                )
            else:
                logger.error(
                    "Couldn't delete serverless cache '%s'. Here's why: %s: %s",
                    cache_name,
                    err.response["Error"]["Code"],
                    err.response["Error"]["Message"],
                )
            raise

    # snippet-end:[python.example_code.elasticache.DeleteServerlessCache]

    def wait_for_cache_available(
        self,
        cache_name: str,
        max_wait_seconds: int = 300,
        poll_interval: int = 10,
    ) -> dict:
        """
        Polls DescribeServerlessCaches until the cache reaches 'available' status.

        :param cache_name: The name of the serverless cache.
        :param max_wait_seconds: Maximum time to wait in seconds (default 300).
        :param poll_interval: Time between polls in seconds (default 10).
        :return: The cache details once available.
        :raises RuntimeError: If the cache cannot be found.
        :raises TimeoutError: If the cache does not become available within the timeout.
        """
        elapsed = 0
        while elapsed < max_wait_seconds:
            cache = self.describe_serverless_cache(cache_name)
            if not cache:
                raise RuntimeError(
                    f"Serverless cache '{cache_name}' was not found while "
                    "waiting for it to become available."
                )
            status = cache.get("Status", "unknown")
            logger.info(
                "Cache '%s' status: %s (elapsed: %ds)", cache_name, status, elapsed
            )
            if status == "available":
                return cache
            time.sleep(poll_interval)
            elapsed += poll_interval

        raise TimeoutError(
            f"Cache '{cache_name}' did not become available within "
            f"{max_wait_seconds} seconds."
        )

    def wait_for_cache_deleted(
        self,
        cache_name: str,
        max_wait_seconds: int = 300,
        poll_interval: int = 10,
    ) -> None:
        """
        Polls DescribeServerlessCaches until the cache is no longer found (deleted).

        :param cache_name: The name of the serverless cache.
        :param max_wait_seconds: Maximum time to wait in seconds (default 300).
        :param poll_interval: Time between polls in seconds (default 10).
        :raises TimeoutError: If the cache is not deleted within the timeout.
        """
        elapsed = 0
        while elapsed < max_wait_seconds:
            try:
                cache = self.describe_serverless_cache(cache_name)
                if not cache:
                    logger.info("Cache '%s' has been deleted.", cache_name)
                    return
                status = cache.get("Status", "unknown")
                logger.info(
                    "Cache '%s' status: %s (elapsed: %ds)",
                    cache_name,
                    status,
                    elapsed,
                )
            except ClientError as err:
                if err.response["Error"]["Code"] == "ServerlessCacheNotFoundFault":
                    logger.info("Cache '%s' has been deleted.", cache_name)
                    return
                raise
            time.sleep(poll_interval)
            elapsed += poll_interval

        raise TimeoutError(
            f"Cache '{cache_name}' was not deleted within "
            f"{max_wait_seconds} seconds."
        )
