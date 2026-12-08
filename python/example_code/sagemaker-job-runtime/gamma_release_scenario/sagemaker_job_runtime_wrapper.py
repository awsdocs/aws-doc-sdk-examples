# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

"""
Amazon SageMaker Job Runtime wrapper class for managing reinforcement fine-tuning
(RFT) rollout operations, including inference requests, rollout completion,
and reward submission.
"""

import json
import logging
from typing import Optional

import boto3
from botocore.exceptions import ClientError

logger = logging.getLogger(__name__)


# snippet-start:[python.example_code.sagemaker-job-runtime.SageMakerJobRuntimeWrapper.decl]
class SageMakerJobRuntimeWrapper:
    """Encapsulates Amazon SageMaker Job Runtime actions."""

    def __init__(self, sagemakerjobruntime_client):
        """
        Initializes the SageMakerJobRuntimeWrapper with an Amazon SageMaker Job Runtime client.

        :param sagemakerjobruntime_client: A Boto3 SageMaker Job Runtime client.
        """
        self.client = sagemakerjobruntime_client

    @classmethod
    def from_client(cls):
        """
        Creates a SageMakerJobRuntimeWrapper instance with a default Boto3 client.

        :return: An instance of SageMakerJobRuntimeWrapper.
        """
        sagemakerjobruntime_client = boto3.client("sagemakerjobruntime")
        return cls(sagemakerjobruntime_client)

    # snippet-end:[python.example_code.sagemaker-job-runtime.SageMakerJobRuntimeWrapper.decl]

    # snippet-start:[python.example_code.sagemaker-job-runtime.Sample]
    def sample(self, job_arn: str, trajectory_id: str, body: bytes) -> dict:
        """
        Sends an inference request to the policy model during a job execution.

        :param job_arn: The ARN of the active training job.
        :param trajectory_id: The trajectory ID for grouping turns into a single rollout.
        :param body: The raw inference request body in OpenAI-compatible JSON format.
        :return: A dict containing the response Body (bytes) and ContentType (str).
        :raises ClientError: If the API call fails (e.g. ValidationException).
        """
        try:
            response = self.client.sample(
                JobArn=job_arn,
                TrajectoryId=trajectory_id,
                Body=body,
            )
            response_body = response["Body"].read()
            content_type = response.get("ContentType", "application/json")
            logger.info(
                "Sample request succeeded for trajectory '%s'.", trajectory_id
            )
            return {"Body": response_body, "ContentType": content_type}
        except ClientError as err:
            if err.response["Error"]["Code"] == "ValidationException":
                logger.error(
                    "Validation error on Sample request: %s",
                    err.response["Error"]["Message"],
                )
            raise

    # snippet-end:[python.example_code.sagemaker-job-runtime.Sample]

    # snippet-start:[python.example_code.sagemaker-job-runtime.SampleWithResponseStream]
    def sample_with_response_stream(
        self, job_arn: str, trajectory_id: str, body: bytes
    ) -> dict:
        """
        Sends a streaming inference request to the policy model during a job execution.
        Returns the full accumulated response body and content type.

        :param job_arn: The ARN of the active training job.
        :param trajectory_id: The trajectory ID for grouping turns into a single rollout.
        :param body: The raw inference request body in OpenAI-compatible JSON format.
        :return: A dict containing the accumulated Body (bytes) and ContentType (str).
        :raises ClientError: If the API call fails (e.g. ResourceNotFoundException).
        """
        try:
            response = self.client.sample_with_response_stream(
                JobArn=job_arn,
                TrajectoryId=trajectory_id,
                Body=body,
            )
            content_type = response.get("ContentType", "application/json")
            # Process the event stream and accumulate payload chunks.
            accumulated = b""
            event_stream = response.get("Body")
            if event_stream is not None:
                for event in event_stream:
                    if "PayloadPart" in event:
                        chunk = event["PayloadPart"].get("Bytes", b"")
                        accumulated += chunk
            logger.info(
                "SampleWithResponseStream succeeded for trajectory '%s'.",
                trajectory_id,
            )
            return {"Body": accumulated, "ContentType": content_type}
        except ClientError as err:
            if err.response["Error"]["Code"] == "ResourceNotFoundException":
                logger.error(
                    "Resource not found for SampleWithResponseStream: %s",
                    err.response["Error"]["Message"],
                )
            raise

    # snippet-end:[python.example_code.sagemaker-job-runtime.SampleWithResponseStream]

    # snippet-start:[python.example_code.sagemaker-job-runtime.CompleteRollout]
    def complete_rollout(
        self,
        job_arn: str,
        trajectory_id: str,
        status: str = "ready",
        client_token: Optional[str] = None,
    ) -> None:
        """
        Marks a rollout as complete, sealing the trajectory for reward submission.

        :param job_arn: The ARN of the training job.
        :param trajectory_id: The trajectory ID to mark as complete.
        :param status: The target status ('ready' or 'failed'). Defaults to 'ready'.
        :param client_token: Optional idempotency token.
        :raises ClientError: If the API call fails (e.g. ConflictException).
        """
        try:
            params = dict()
            params["JobArn"] = job_arn
            params["TrajectoryId"] = trajectory_id
            params["Status"] = status
            if client_token is not None:
                params["ClientToken"] = client_token
            self.client.complete_rollout(**params)
            logger.info(
                "CompleteRollout succeeded for trajectory '%s' with status '%s'.",
                trajectory_id,
                status,
            )
        except ClientError as err:
            if err.response["Error"]["Code"] == "ConflictException":
                logger.error(
                    "Conflict on CompleteRollout: %s",
                    err.response["Error"]["Message"],
                )
            raise

    # snippet-end:[python.example_code.sagemaker-job-runtime.CompleteRollout]

    # snippet-start:[python.example_code.sagemaker-job-runtime.UpdateReward]
    def update_reward(
        self,
        job_arn: str,
        trajectory_id: str,
        rewards: list,
        client_token: Optional[str] = None,
    ) -> None:
        """
        Updates the reward values for a completed trajectory.

        :param job_arn: The ARN of the training job.
        :param trajectory_id: The trajectory ID to update with reward values.
        :param rewards: A list of reward values (floats), one per turn.
        :param client_token: Optional idempotency token.
        :raises ClientError: If the API call fails (e.g. ValidationException).
        """
        try:
            params = dict()
            params["JobArn"] = job_arn
            params["TrajectoryId"] = trajectory_id
            params["Rewards"] = rewards
            if client_token is not None:
                params["ClientToken"] = client_token
            self.client.update_reward(**params)
            logger.info(
                "UpdateReward succeeded for trajectory '%s' with %d reward(s).",
                trajectory_id,
                len(rewards),
            )
        except ClientError as err:
            if err.response["Error"]["Code"] == "ValidationException":
                logger.error(
                    "Validation error on UpdateReward: %s",
                    err.response["Error"]["Message"],
                )
            raise

    # snippet-end:[python.example_code.sagemaker-job-runtime.UpdateReward]
