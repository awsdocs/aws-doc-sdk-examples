# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

"""
Amazon SageMaker Job Runtime Hello example.
Demonstrates how to create a SageMaker Job Runtime client and send a simple
inference request using the Sample API.
"""

import json
import logging

import boto3
from botocore.exceptions import ClientError

logger = logging.getLogger(__name__)


# snippet-start:[python.example_code.sagemaker-job-runtime.Hello]
def hello_sagemaker_job_runtime(
    job_arn: str, trajectory_id: str, prompt: str
) -> None:
    """
    Sends a simple inference request to the SageMaker Job Runtime service
    using the Sample API, demonstrating basic connectivity and usage.

    :param job_arn: The ARN of the active reinforcement fine-tuning job.
    :param trajectory_id: A unique trajectory ID for the rollout session.
    :param prompt: The user prompt to send to the model.
    """
    client = boto3.client("sagemakerjobruntime")

    request_body = json.dumps(
        {"messages": [{"role": "user", "content": prompt}]}
    ).encode("utf-8")

    try:
        response = client.sample(
            JobArn=job_arn,
            TrajectoryId=trajectory_id,
            Body=request_body,
        )
        response_body = response["Body"].read()
        content_type = response.get("ContentType", "application/json")
        print(f"Content-Type: {content_type}")
        print(f"Response: {response_body.decode('utf-8')}")
    except ClientError as err:
        logger.error(
            "Error calling Sample API: %s: %s",
            err.response["Error"]["Code"],
            err.response["Error"]["Message"],
        )
        raise


# snippet-end:[python.example_code.sagemaker-job-runtime.Hello]


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    hello_sagemaker_job_runtime(
        job_arn="arn:aws:sagemaker:us-east-1:123456789012:job/AgentRFT/my-training-job",
        trajectory_id="trajectory-hello-001",
        prompt="What is reinforcement fine-tuning?",
    )
