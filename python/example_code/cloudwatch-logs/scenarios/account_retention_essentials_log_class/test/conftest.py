# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

"""
Contains common test fixtures used to run unit tests.
"""

import os
import sys

import pytest

script_dir = os.path.dirname(os.path.abspath(__file__))

# Add the scenario folder so the example modules can be imported.
sys.path.append(os.path.dirname(script_dir))

# Add the python folder so test_tools and demo_tools can be imported without setup.
sys.path.append(os.path.join(script_dir, "..", "..", "..", "..", ".."))

from test_tools.fixtures.common import *  # noqa: E402,F401,F403


@pytest.fixture(autouse=True)
def default_region(monkeypatch):
    """Ensures that Boto3 clients can be created when no Region is configured."""
    if not os.environ.get("AWS_DEFAULT_REGION"):
        monkeypatch.setenv("AWS_DEFAULT_REGION", "us-east-1")
