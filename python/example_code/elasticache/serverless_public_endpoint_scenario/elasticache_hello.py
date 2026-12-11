# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

"""
Hello Amazon ElastiCache!

Demonstrates the simplest possible interaction with the Amazon ElastiCache
service by listing existing serverless caches using DescribeServerlessCaches.
"""

import logging

import boto3
from botocore.exceptions import ClientError

logger = logging.getLogger(__name__)


# snippet-start:[python.example_code.elasticache.Hello]
def hello_elasticache() -> None:
    """
    Lists existing ElastiCache serverless caches in the account.

    Uses a paginator with a page size of 10 to retrieve serverless caches
    and prints the name, engine, status, and connection type for each.
    """
    client = boto3.client("elasticache")
    paginator = client.get_paginator("describe_serverless_caches")

    print("Hello, Amazon ElastiCache! Let's list your serverless caches:\n")

    cache_count = 0
    try:
        for page in paginator.paginate(PaginationConfig={"PageSize": 10}):
            for cache in page.get("ServerlessCaches", list()):
                cache_count += 1
                print(
                    f"  {cache_count}. {cache.get('ServerlessCacheName', 'N/A')}"
                    f" | Engine: {cache.get('Engine', 'N/A')}"
                    f" | Status: {cache.get('Status', 'N/A')}"
                    f" | Connection: {cache.get('ConnectionType', 'N/A')}"
                )
    except ClientError as err:
        logger.error(
            "Couldn't list serverless caches. Here's why: %s: %s",
            err.response["Error"]["Code"],
            err.response["Error"]["Message"],
        )
        raise

    if cache_count == 0:
        print("  No serverless caches found in this account/region.")

    print(f"\nTotal serverless caches found: {cache_count}")


# snippet-end:[python.example_code.elasticache.Hello]


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    hello_elasticache()
