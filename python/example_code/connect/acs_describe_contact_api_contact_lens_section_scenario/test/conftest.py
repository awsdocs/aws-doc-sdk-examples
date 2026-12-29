# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

"""
Pytest configuration for the Amazon Connect DescribeContact Contact Lens tests.
Adds the parent folder to sys.path so that the wrapper and scenario modules
can be imported in tests.
"""

import sys
import os

# Make the example modules importable from the test/ subdirectory.
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def pytest_configure(config):
    """Register the 'integ' marker so pytest doesn't warn about unknown markers."""
    config.addinivalue_line(
        "markers",
        "integ: integration test that requires AWS credentials and may incur charges.",
    )
