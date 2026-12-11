# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

"""
Pytest configuration for ElastiCache Serverless Public Endpoint tests.
Adds the parent folder to sys.path so the example modules can be imported.
"""

import os
import sys

import pytest

# Add the parent directory to sys.path so we can import the example modules.
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))


def pytest_configure(config):
    """Register custom markers."""
    config.addinivalue_line(
        "markers",
        "integ: integration test that requires and uses AWS resources.",
    )
