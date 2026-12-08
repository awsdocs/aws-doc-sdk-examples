# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

"""
Test configuration for SageMaker Job Runtime gamma release scenario tests.
Adds the parent directory to sys.path so that the wrapper and scenario modules
can be imported.
"""

import sys
import os

# Add the parent folder (gamma_release_scenario/) to the Python path so
# tests can import the wrapper and scenario modules.
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))


def pytest_configure(config):
    """Register the 'integ' marker for integration tests."""
    config.addinivalue_line(
        "markers",
        "integ: integration test that requires and uses AWS resources.",
    )
