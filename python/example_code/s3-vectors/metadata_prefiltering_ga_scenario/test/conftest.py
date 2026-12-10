# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

"""
Contains common test fixtures used to run unit tests.
"""

import os
import sys

script_dir = os.path.dirname(os.path.abspath(__file__))

# Add the example folder so the wrapper and scenario modules can be imported.
sys.path.append(os.path.dirname(script_dir))

# Add the python folder so test_tools can be found without extra setup.
sys.path.append(os.path.join(script_dir, "../../../.."))

from test_tools.fixtures.common import *
