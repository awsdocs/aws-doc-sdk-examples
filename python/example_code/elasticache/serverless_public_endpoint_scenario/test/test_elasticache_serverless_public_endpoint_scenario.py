# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

"""
Unit tests for the ElastiCache Serverless Public Endpoint scenario.

Uses a mocked wrapper. No real AWS calls are made.
"""

from unittest.mock import MagicMock, patch

import pytest
from botocore.exceptions import ClientError

import elasticache_serverless_public_endpoint_scenario as scenario

CACHE_NAME = "test-public-valkey-cache"


def _client_error(code):
    return ClientError({"Error": {"Code": code, "Message": "test"}}, "Operation")


def _make_wrapper():
    wrapper = MagicMock()
    cache = {
        "ServerlessCacheName": CACHE_NAME,
        "Status": "available",
        "ConnectionType": "public",
        "Endpoint": {"Address": "example.invalid", "Port": 6379},
    }
    wrapper.create_serverless_cache.return_value = cache
    wrapper.wait_for_cache_available.return_value = cache
    wrapper.describe_serverless_cache.return_value = cache
    wrapper.delete_serverless_cache.return_value = cache
    return wrapper


def test_run_scenario_deletes_cache_it_created():
    wrapper = _make_wrapper()
    scenario.run_scenario(wrapper, CACHE_NAME)
    wrapper.delete_serverless_cache.assert_called_once_with(CACHE_NAME)
    wrapper.wait_for_cache_deleted.assert_called_once_with(CACHE_NAME)


def test_run_scenario_does_not_delete_when_create_fails():
    wrapper = _make_wrapper()
    wrapper.create_serverless_cache.side_effect = _client_error(
        "ServerlessCacheAlreadyExistsFault"
    )
    with pytest.raises(ClientError):
        scenario.run_scenario(wrapper, CACHE_NAME)
    wrapper.delete_serverless_cache.assert_not_called()


def test_run_scenario_deletes_cache_when_later_step_fails():
    wrapper = _make_wrapper()
    wrapper.wait_for_cache_available.side_effect = TimeoutError("timeout")
    with pytest.raises(TimeoutError):
        scenario.run_scenario(wrapper, CACHE_NAME)
    wrapper.delete_serverless_cache.assert_called_once_with(CACHE_NAME)


def test_run_scenario_raises_when_cleanup_fails():
    wrapper = _make_wrapper()
    wrapper.delete_serverless_cache.side_effect = _client_error("AccessDeniedException")
    with pytest.raises(RuntimeError, match=CACHE_NAME):
        scenario.run_scenario(wrapper, CACHE_NAME)


def test_main_returns_zero_on_success():
    with patch.object(scenario.boto3, "client"), patch.object(
        scenario, "ElastiCacheServerlessWrapper", return_value=_make_wrapper()
    ):
        assert scenario.main() == 0


def test_main_returns_one_when_cleanup_fails(capsys):
    wrapper = _make_wrapper()
    wrapper.delete_serverless_cache.side_effect = _client_error("AccessDeniedException")
    with patch.object(scenario.boto3, "client"), patch.object(
        scenario, "ElastiCacheServerlessWrapper", return_value=wrapper
    ):
        assert scenario.main() == 1
    assert "Scenario complete!" not in capsys.readouterr().out


def test_main_uses_unique_cache_names():
    names = []
    for _ in range(2):
        wrapper = _make_wrapper()
        with patch.object(scenario.boto3, "client"), patch.object(
            scenario, "ElastiCacheServerlessWrapper", return_value=wrapper
        ):
            scenario.main()
        names.append(wrapper.create_serverless_cache.call_args.kwargs["cache_name"])
    assert names[0] != names[1]
