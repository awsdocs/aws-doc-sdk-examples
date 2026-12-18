# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

"""
Amazon ElastiCache Serverless Public Endpoint Scenario

This scenario demonstrates the complete lifecycle of creating and managing an
Amazon ElastiCache Serverless cache with a public endpoint — the new feature
that allows internet-accessible caches without any VPC configuration.

The scenario covers:
1. Creating a serverless Valkey cache with a public endpoint.
2. Waiting for the cache to become available.
3. Describing the cache and verifying public endpoint details.
4. Displaying connection information.
5. Cleaning up by deleting the cache.
"""

import logging
import sys
import uuid

import boto3

from elasticache_serverless_public_endpoint_wrapper import ElastiCacheServerlessWrapper

logger = logging.getLogger(__name__)

CACHE_NAME_PREFIX = "my-public-valkey-cache"


# snippet-start:[python.example_code.elasticache.Scenario_ServerlessPublicEndpoint]
def run_scenario(wrapper: ElastiCacheServerlessWrapper, cache_name: str) -> None:
    """
    Runs the ElastiCache Serverless Public Endpoint scenario.

    :param wrapper: An instance of ElastiCacheServerlessWrapper.
    :param cache_name: The name for the serverless cache to create.
    """
    print("-" * 88)
    print("Welcome to the Amazon ElastiCache Serverless Public Endpoint Scenario!")
    print("-" * 88)

    # Only delete a cache that this run created. If creation fails, for example
    # because a cache with this name already exists, nothing is deleted.
    created = False
    try:
        # Step 1: Create a serverless cache with a public endpoint
        print(f"\nStep 1: Creating serverless cache '{cache_name}' with a public endpoint...")
        cache = wrapper.create_serverless_cache(
            cache_name=cache_name,
            engine="valkey",
            major_engine_version="9",
            connection_type="public",
            user_group_id="default.iam-user-group",
            description="Demo serverless cache with public endpoint",
        )
        created = True
        print(f"  Cache '{cache['ServerlessCacheName']}' is now '{cache['Status']}'.")

        # Step 2: Wait for the cache to become available
        print("\nStep 2: Waiting for the cache to become available...")
        cache = wrapper.wait_for_cache_available(cache_name)
        print(f"  Cache '{cache['ServerlessCacheName']}' is now '{cache['Status']}'.")

        # Step 3: Describe the cache and verify public endpoint details
        print("\nStep 3: Describing cache and verifying public endpoint details...")
        cache = wrapper.describe_serverless_cache(cache_name)
        print(f"  Cache Name:        {cache.get('ServerlessCacheName')}")
        print(f"  Engine:            {cache.get('Engine')}")
        print(f"  Engine Version:    {cache.get('MajorEngineVersion')}")
        print(f"  Status:            {cache.get('Status')}")
        print(f"  Connection Type:   {cache.get('ConnectionType')}")
        endpoint = cache.get("Endpoint", dict())
        print(f"  Endpoint Address:  {endpoint.get('Address')}")
        print(f"  Endpoint Port:     {endpoint.get('Port')}")
        print(f"  User Group ID:     {cache.get('UserGroupId')}")
        print(f"  ARN:               {cache.get('ARN')}")

        # Verify public endpoint
        connection_type = cache.get("ConnectionType", "")
        if connection_type == "public":
            print("\n  ✓ Confirmed: Connection type is 'public'.")
        else:
            print(f"\n  ✗ Unexpected connection type: '{connection_type}'.")

        # Step 4: Display connection information
        print("\nStep 4: Connection information for the public endpoint:")
        print(f"  Endpoint:       {endpoint.get('Address')}:{endpoint.get('Port')}")
        print("  Authentication: IAM authentication is required (TLS 1.3).")
        print("  Connection methods:")
        print("    - GLIDE client (handles IAM token generation automatically)")
        print("    - Developer Toolkit for ElastiCache (generates IAM auth token)")
        print("    - Manual SigV4 signing (generate IAM auth token with AWS SDK)")
        print("  TLS:            All public endpoint connections require TLS 1.3.")

    finally:
        if created:
            cleanup(wrapper, cache_name)

    print("\n" + "-" * 88)


def cleanup(wrapper: ElastiCacheServerlessWrapper, cache_name: str) -> None:
    """
    Cleans up the resources created during the scenario.

    :param wrapper: An instance of ElastiCacheServerlessWrapper.
    :param cache_name: The name of the serverless cache to delete.
    :raises RuntimeError: If the deletion fails or cannot be confirmed.
    """
    print(f"\nCleanup: Deleting serverless cache '{cache_name}'...")
    try:
        cache = wrapper.delete_serverless_cache(cache_name)
        print(f"  Cache '{cache['ServerlessCacheName']}' status: '{cache['Status']}'.")
        print("  Waiting for cache deletion to complete...")
        wrapper.wait_for_cache_deleted(cache_name)
        print(f"  Cache '{cache_name}' has been deleted.")
    except Exception as err:
        raise RuntimeError(
            f"Cleanup failed. Check whether serverless cache '{cache_name}' "
            "still exists and delete it to avoid charges."
        ) from err


# snippet-end:[python.example_code.elasticache.Scenario_ServerlessPublicEndpoint]


def main() -> int:
    """
    Entry point for the ElastiCache Serverless Public Endpoint scenario.

    :return: 0 if the scenario and its cleanup succeeded, otherwise 1.
    """
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")

    # Use a unique name so the scenario never touches an existing cache.
    cache_name = f"{CACHE_NAME_PREFIX}-{uuid.uuid4().hex[:8]}"

    elasticache_client = boto3.client("elasticache")
    wrapper = ElastiCacheServerlessWrapper(elasticache_client)

    try:
        run_scenario(wrapper, cache_name)
        print("\nScenario complete!")
    except Exception as err:
        logger.error("Scenario failed: %s", err, exc_info=err.__cause__ is not None)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
