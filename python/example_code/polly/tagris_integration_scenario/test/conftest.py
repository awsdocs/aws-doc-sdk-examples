# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

"""
Contains common test fixtures used to run unit tests.
"""

import os
import sys

# Make the example code (parent folder) and test_tools importable, regardless
# of the directory pytest is run from.
script_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.append(os.path.dirname(script_dir))
sys.path.append(os.path.abspath(os.path.join(script_dir, "..", "..", "..", "..")))

from test_tools.fixtures.common import *  # noqa: E402,F401,F403
