# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

"""
Integration test for the Polly Tagris integration scenario.
Runs the full scenario against real AWS with cleanup in try/finally.
Marked with @pytest.mark.integ — only runs after merge, not in the PR check.
"""

import boto3
import pytest

from polly_tagging_wrapper import PollyWrapper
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
            # Safety cleanup in case the scenario's own cleanup failed. This
            # only touches the unique lexicon that this run created.
            if scenario.lexicon_created:
                try:
                    polly_client.delete_lexicon(Name=scenario.lexicon_name)
                except polly_client.exceptions.LexiconNotFoundException:
                    pass
