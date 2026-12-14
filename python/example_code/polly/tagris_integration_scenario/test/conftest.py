# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

"""
Pytest configuration for the Polly Tagris integration scenario tests.
Makes the parent folder (the example code) importable.
"""

import sys
import os

# Add the parent folder to sys.path so test modules can import the example code.
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def pytest_configure(config):
    """Register custom markers."""
    config.addinivalue_line(
        "markers",
        "integ: integration test that requires AWS credentials and may incur charges.",
    )
