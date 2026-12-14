# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

"""
Integration test for the Polly Tagris integration scenario.
Runs the full scenario against real AWS with cleanup in try/finally.
Marked with @pytest.mark.integ — only runs after merge, not in the PR check.
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import boto3
import pytest

from polly_wrapper import PollyWrapper
from polly_tagris_scenario import PollyTagrisScenario


@pytest.mark.integ
class TestPollyTagrisIntegration:
    def test_full_scenario(self):
        """
        Run the entire Tagris integration scenario end-to-end against
        real AWS. The scenario's run() method has try/finally for cleanup.
        """
        polly_client = boto3.client("polly")
        wrapper = PollyWrapper(polly_client)
        scenario = PollyTagrisScenario(wrapper)
        try:
            scenario.run()
        finally:
            # Safety cleanup in case the scenario's own cleanup failed
            try:
                polly_client.delete_lexicon(Name="TagDemoLexicon")
            except polly_client.exceptions.LexiconNotFoundException:
                pass
            except Exception:
                pass
