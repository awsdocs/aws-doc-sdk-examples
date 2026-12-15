# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

"""
Contains common test configuration used to run unit tests.
"""

import os
import sys

# Add the parent directory so tests can import the wrapper and scenario modules.
script_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.append(os.path.dirname(script_dir))


def pytest_configure(config):
    config.addinivalue_line(
        "markers",
        "integ: integration test that requires and uses AWS resources. "
        "Use of this tag is likely to incur charges on your account.",
    )
