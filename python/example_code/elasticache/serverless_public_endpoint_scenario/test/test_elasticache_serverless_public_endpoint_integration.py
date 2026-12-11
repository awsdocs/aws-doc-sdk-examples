# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

"""
Integration test for the ElastiCache Serverless Public Endpoint scenario.

This test runs the full scenario against real AWS resources.
It is marked with @pytest.mark.integ and only runs after merge.
"""

import pytest
import boto3
from botocore.exceptions import ClientError

from elasticache_serverless_public_endpoint_wrapper import ElastiCacheServerlessWrapper
from elasticache_serverless_public_endpoint_scenario import run_scenario, cleanup


@pytest.mark.integ
class TestElastiCacheServerlessPublicEndpointIntegration:
    """Integration test for the full scenario."""

    def test_scenario_end_to_end(self):
        """
        Run the full ElastiCache Serverless Public Endpoint scenario
        against real AWS resources.
        """
        cache_name = "integ-test-public-valkey-cache"
        client = boto3.client("elasticache")
        wrapper = ElastiCacheServerlessWrapper(client)

        try:
            run_scenario(wrapper, cache_name)
        finally:
            try:
                cleanup(wrapper, cache_name)
            except ClientError as err:
                if err.response["Error"]["Code"] != "ServerlessCacheNotFoundFault":
                    raise
