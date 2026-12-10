# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

"""
Integration test for the S3 Vectors Metadata Prefiltering scenario.
Runs the full scenario against real AWS with cleanup in try/finally.
Marked @pytest.mark.integ — only runs after merge, not in pre-PR checks.
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import random

import boto3
import pytest

from s3_vectors_wrapper import S3VectorsWrapper
from s3_vectors_metadata_prefiltering_scenario import MetadataPrefilteringScenario


@pytest.mark.integ
def test_metadata_prefiltering_scenario():
    """
    Integration test: runs the full metadata prefiltering basics scenario
    end-to-end against live AWS, with cleanup in try/finally.
    """
    suffix = random.randint(10000, 99999)
    bucket_name = "integ-prefilter-test-%d" % suffix
    index_name = "integ-index-%d" % suffix

    client = boto3.client("s3vectors")
    wrapper = S3VectorsWrapper(client)
    scenario = MetadataPrefilteringScenario(wrapper)

    try:
        scenario.run(bucket_name, index_name)
    finally:
        # Cleanup is already handled inside scenario.run via try/finally,
        # but we add a safety net here as well.
        try:
            wrapper.delete_index(bucket_name, index_name)
        except Exception:
            pass
        try:
            wrapper.delete_vector_bucket(bucket_name)
        except Exception:
            pass
