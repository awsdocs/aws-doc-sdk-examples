# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

"""
Amazon SageMaker Job Runtime Gamma Release Scenario.

This scenario demonstrates a complete reinforcement fine-tuning (RFT) rollout
lifecycle using the Amazon SageMaker Job Runtime API:

1. Send a synchronous inference request (Sample).
2. Send a streaming inference request (SampleWithResponseStream).
3. Complete the rollout (CompleteRollout).
4. Submit reward values (UpdateReward).
"""

# snippet-start:[python.example_code.sagemaker-job-runtime.Scenario_GammaRelease]

import json
import logging
import uuid

import boto3
from botocore.exceptions import ClientError

from sagemaker_job_runtime_wrapper import SageMakerJobRuntimeWrapper

logger = logging.getLogger(__name__)


def run_gamma_release_scenario(
    job_arn: str,
    trajectory_id: str = None,
    wrapper: SageMakerJobRuntimeWrapper = None,
) -> None:
    """
    Runs the complete gamma release RFT rollout lifecycle scenario.

    :param job_arn: The ARN of the active reinforcement fine-tuning job.
    :param trajectory_id: Optional trajectory ID. If None, a UUID-based one is generated.
    :param wrapper: Optional pre-configured wrapper instance. If None, one is created.
    """
    if trajectory_id is None:
        trajectory_id = f"trajectory-{uuid.uuid4().hex[:8]}"

    if wrapper is None:
        wrapper = SageMakerJobRuntimeWrapper.from_client()

    print("=" * 60)
    print("Amazon SageMaker Job Runtime - Gamma Release Scenario")
    print("=" * 60)
    print(f"Job ARN:       {job_arn}")
    print(f"Trajectory ID: {trajectory_id}")
    print("-" * 60)

    # Step 1: Send a synchronous inference request (Sample)
    print("\nStep 1: Sending synchronous inference request (Sample)...")
    prompt_1 = {
        "messages": [
            {
                "role": "user",
                "content": "Solve the equation: 2x + 5 = 15. Show your steps.",
            }
        ]
    }
    body_1 = json.dumps(prompt_1).encode("utf-8")

    try:
        result_1 = wrapper.sample(
            job_arn=job_arn,
            trajectory_id=trajectory_id,
            body=body_1,
        )
        print(f"  Content-Type: {result_1['ContentType']}")
        print(f"  Response: {result_1['Body'].decode('utf-8')}")
    except ClientError as err:
        print(f"  Error in Step 1 (Sample): {err.response['Error']['Message']}")
        raise

    # Step 2: Send a streaming inference request (SampleWithResponseStream)
    print("\nStep 2: Sending streaming inference request (SampleWithResponseStream)...")
    prompt_2 = {
        "messages": [
            {
                "role": "user",
                "content": "Now explain how to solve quadratic equations step by step.",
            }
        ]
    }
    body_2 = json.dumps(prompt_2).encode("utf-8")

    try:
        result_2 = wrapper.sample_with_response_stream(
            job_arn=job_arn,
            trajectory_id=trajectory_id,
            body=body_2,
        )
        print(f"  Content-Type: {result_2['ContentType']}")
        print(f"  Accumulated response: {result_2['Body'].decode('utf-8')}")
    except ClientError as err:
        print(
            f"  Error in Step 2 (SampleWithResponseStream): "
            f"{err.response['Error']['Message']}"
        )
        raise

    # Step 3: Complete the rollout (CompleteRollout)
    print("\nStep 3: Completing rollout (CompleteRollout)...")
    try:
        wrapper.complete_rollout(
            job_arn=job_arn,
            trajectory_id=trajectory_id,
            status="ready",
        )
        print("  Rollout completed successfully. Trajectory is sealed.")
    except ClientError as err:
        print(
            f"  Error in Step 3 (CompleteRollout): "
            f"{err.response['Error']['Message']}"
        )
        raise

    # Step 4: Submit reward values (UpdateReward)
    print("\nStep 4: Submitting reward values (UpdateReward)...")
    rewards = [0.85, 0.92]
    try:
        wrapper.update_reward(
            job_arn=job_arn,
            trajectory_id=trajectory_id,
            rewards=rewards,
        )
        print(f"  Rewards submitted: {rewards}")
        print("  Trajectory transitioned to reward-received status.")
    except ClientError as err:
        print(
            f"  Error in Step 4 (UpdateReward): "
            f"{err.response['Error']['Message']}"
        )
        raise

    # Summary
    print("\n" + "=" * 60)
    print("Scenario Complete!")
    print(f"  Trajectory ID: {trajectory_id}")
    print(f"  Turns captured: 2")
    print(f"  Rewards submitted: {rewards}")
    print(
        "  The trajectory is now eligible for processing by the training loop."
    )
    print("=" * 60)


# snippet-end:[python.example_code.sagemaker-job-runtime.Scenario_GammaRelease]


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    run_gamma_release_scenario(
        job_arn="arn:aws:sagemaker:us-east-1:123456789012:job/AgentRFT/my-training-job",
    )
