# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

"""
Configuration file for pytest.
Adds the example folder and the scenarios folder to sys.path
so that the wrapper and scenario modules can be imported in tests.
"""

import sys
import os

# Add the example root folder (parent of test/) so connect_wrapper is importable.
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
# Add the scenarios/ folder so scenario_connect_basics is importable.
sys.path.insert(
    0,
    os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scenarios"
    ),
)


def pytest_configure(config):
    config.addinivalue_line(
        "markers",
        "integ: integration test that requires and uses AWS resources. "
        "Use of this tag is likely to incur charges on your account.",
    )
