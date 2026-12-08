# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

"""
Integration test for the SageMaker Job Runtime Gamma Release scenario.
Runs the full scenario against real AWS resources.
Marked with @pytest.mark.integ — only runs after merge, not in pre-PR checks.
"""

import os

import pytest

from gamma_release_scenario import run_gamma_release_scenario


@pytest.mark.integ
class TestGammaReleaseIntegration:
    def test_full_scenario_runs_successfully(self):
        """
        Run the complete gamma release scenario against a real SageMaker
        reinforcement fine-tuning job. Requires JOB_ARN environment variable.
        """
        job_arn = os.environ.get(
            "SAGEMAKER_JOB_ARN",
            "arn:aws:sagemaker:us-east-1:123456789012:job/AgentRFT/my-training-job",
        )

        try:
            run_gamma_release_scenario(job_arn=job_arn)
        finally:
            # No resources are created by this scenario, so no cleanup needed.
            print("Integration test completed. No cleanup required.")
