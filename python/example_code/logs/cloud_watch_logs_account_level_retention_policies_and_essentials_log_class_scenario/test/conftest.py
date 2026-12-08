# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

"""
Test configuration for CloudWatch Logs account-level retention scenario tests.
Adds the parent folder to sys.path so the example modules can be imported.
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def pytest_configure(config):
    config.addinivalue_line(
        "markers",
        "integ: integration test that requires and uses AWS resources. "
        "Use of this tag is likely to incur charges on your account.",
    )
