# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

"""
Contains common test fixtures used to run unit tests.
"""

import os
import sys

# This is needed so Python can find test_tools on the path.
sys.path.append("../..")
# Let the tests import the wrapper and scenario modules from the parent folder.
script_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.append(os.path.dirname(script_dir))
# Also find test_tools when pytest is run from inside the test folder.
sys.path.append(os.path.abspath(os.path.join(script_dir, "..", "..", "..")))

from test_tools.fixtures.common import *  # noqa: E402, F401, F403
