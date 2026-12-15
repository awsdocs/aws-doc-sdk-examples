# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

"""
Contains common test fixtures used to run unit tests.
"""

import os
import sys

script_dir = os.path.dirname(os.path.abspath(__file__))

# Add relative path to include the wrapper and scenario modules.
sys.path.append(os.path.dirname(script_dir))

# Add relative path to include test_tools and demo_tools from the python folder.
sys.path.append(os.path.join(script_dir, "../../../.."))

from test_tools.fixtures.common import *  # noqa
