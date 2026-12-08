# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

"""
Unit tests for the SageMaker Job Runtime wrapper class.
Uses botocore.stub.Stubber for all operations except SampleWithResponseStream
(which returns an EventStream that the Stubber cannot handle, so we use
unittest.mock for that specific method).
"""

import io
import json
from unittest.mock import MagicMock, patch

import boto3
import pytest
from botocore.exceptions import ClientError
from botocore.stub import Stubber
from botocore.response import StreamingBody

from sagemaker_job_runtime_wrapper import SageMakerJobRuntimeWrapper


# ---------------------------------------------------------------------------
# Shared fixture values – all satisfy service model constraints
# ---------------------------------------------------------------------------
JOB_ARN = "arn:aws:sagemaker:us-east-1:123456789012:job/AgentRFT/my-training-job"
TRAJECTORY_ID = "trajectory-unit-test-001"
REQUEST_BODY = json.dumps(
    {"messages": [{"role": "user", "content": "Hello, model!"}]}
).encode("utf-8")
RESPONSE_BODY_BYTES = json.dumps(
    {"choices": [{"message": {"role": "assistant", "content": "Hi there!"}}]}
).encode("utf-8")


# ---------------------------------------------------------------------------
# Helper: create a wrapper backed by a real boto3 client + Stubber
# ---------------------------------------------------------------------------
def _make_wrapper_and_stubber():
    """Create a SageMakerJobRuntimeWrapper with a stubbed client."""
    client = boto3.client(
        "sagemakerjobruntime", region_name="us-east-1"
    )
    stubber = Stubber(client)
    wrapper = SageMakerJobRuntimeWrapper(client)
    return wrapper, stubber


# ===========================================================================
# Sample – success
# ===========================================================================
class TestSampleSuccess:
    def test_sample_returns_response(self):
        wrapper, stubber = _make_wrapper_and_stubber()

        # Build a StreamingBody for the response Body field.
        body_stream = StreamingBody(
            io.BytesIO(RESPONSE_BODY_BYTES), len(RESPONSE_BODY_BYTES)
        )

        stubber.add_response(
            "sample",
            {
                "Body": body_stream,
                "ContentType": "application/json",
            },
            {
                "JobArn": JOB_ARN,
                "TrajectoryId": TRAJECTORY_ID,
                "Body": REQUEST_BODY,
            },
        )

        stubber.activate()
        result = wrapper.sample(JOB_ARN, TRAJECTORY_ID, REQUEST_BODY)
        stubber.deactivate()

        assert result["ContentType"] == "application/json"
        assert result["Body"] == RESPONSE_BODY_BYTES
        stubber.assert_no_pending_responses()


# ===========================================================================
# Sample – error (ValidationException)
# ===========================================================================
class TestSampleError:
    def test_sample_validation_exception(self):
        wrapper, stubber = _make_wrapper_and_stubber()

        stubber.add_client_error(
            "sample",
            service_error_code="ValidationException",
            service_message="Invalid request body format.",
            expected_params={
                "JobArn": JOB_ARN,
                "TrajectoryId": TRAJECTORY_ID,
                "Body": REQUEST_BODY,
            },
        )

        stubber.activate()
        with pytest.raises(ClientError) as exc_info:
            wrapper.sample(JOB_ARN, TRAJECTORY_ID, REQUEST_BODY)
        stubber.deactivate()

        assert exc_info.value.response["Error"]["Code"] == "ValidationException"
        stubber.assert_no_pending_responses()


# ===========================================================================
# SampleWithResponseStream – success
# (EventStream cannot be stubbed via Stubber; use unittest.mock instead)
# ===========================================================================
class TestSampleWithResponseStreamSuccess:
    def test_sample_with_response_stream_returns_response(self):
        wrapper, _stubber = _make_wrapper_and_stubber()

        # Build a mock EventStream that yields PayloadPart events.
        chunk_1 = b'{"choices": [{"delta": {"content": "Hello"}}]}'
        chunk_2 = b'{"choices": [{"delta": {"content": " world"}}]}'

        mock_event_stream = [
            {"PayloadPart": {"Bytes": chunk_1}},
            {"PayloadPart": {"Bytes": chunk_2}},
        ]

        mock_response = {
            "ContentType": "application/json",
            "Body": mock_event_stream,
        }

        wrapper.client.sample_with_response_stream = MagicMock(
            return_value=mock_response
        )

        result = wrapper.sample_with_response_stream(
            JOB_ARN, TRAJECTORY_ID, REQUEST_BODY
        )

        assert result["ContentType"] == "application/json"
        assert result["Body"] == chunk_1 + chunk_2
        wrapper.client.sample_with_response_stream.assert_called_once_with(
            JobArn=JOB_ARN,
            TrajectoryId=TRAJECTORY_ID,
            Body=REQUEST_BODY,
        )


# ===========================================================================
# SampleWithResponseStream – error (ResourceNotFoundException)
# ===========================================================================
class TestSampleWithResponseStreamError:
    def test_sample_with_response_stream_not_found(self):
        wrapper, _stubber = _make_wrapper_and_stubber()

        error_response = {
            "Error": {
                "Code": "ResourceNotFoundException",
                "Message": "Job not found.",
            }
        }
        wrapper.client.sample_with_response_stream = MagicMock(
            side_effect=ClientError(error_response, "SampleWithResponseStream")
        )

        with pytest.raises(ClientError) as exc_info:
            wrapper.sample_with_response_stream(
                JOB_ARN, TRAJECTORY_ID, REQUEST_BODY
            )

        assert (
            exc_info.value.response["Error"]["Code"]
            == "ResourceNotFoundException"
        )


# ===========================================================================
# CompleteRollout – success
# ===========================================================================
class TestCompleteRolloutSuccess:
    def test_complete_rollout_succeeds(self):
        wrapper, stubber = _make_wrapper_and_stubber()

        stubber.add_response(
            "complete_rollout",
            {},
            {
                "JobArn": JOB_ARN,
                "TrajectoryId": TRAJECTORY_ID,
                "Status": "ready",
            },
        )

        stubber.activate()
        wrapper.complete_rollout(JOB_ARN, TRAJECTORY_ID, status="ready")
        stubber.deactivate()
        stubber.assert_no_pending_responses()


# ===========================================================================
# CompleteRollout – error (ConflictException)
# ===========================================================================
class TestCompleteRolloutError:
    def test_complete_rollout_conflict(self):
        wrapper, stubber = _make_wrapper_and_stubber()

        stubber.add_client_error(
            "complete_rollout",
            service_error_code="ConflictException",
            service_message="Trajectory already completed.",
            expected_params={
                "JobArn": JOB_ARN,
                "TrajectoryId": TRAJECTORY_ID,
                "Status": "ready",
            },
        )

        stubber.activate()
        with pytest.raises(ClientError) as exc_info:
            wrapper.complete_rollout(JOB_ARN, TRAJECTORY_ID, status="ready")
        stubber.deactivate()

        assert exc_info.value.response["Error"]["Code"] == "ConflictException"
        stubber.assert_no_pending_responses()


# ===========================================================================
# UpdateReward – success
# ===========================================================================
class TestUpdateRewardSuccess:
    def test_update_reward_succeeds(self):
        wrapper, stubber = _make_wrapper_and_stubber()

        stubber.add_response(
            "update_reward",
            {},
            {
                "JobArn": JOB_ARN,
                "TrajectoryId": TRAJECTORY_ID,
                "Rewards": [0.85, 0.92],
            },
        )

        stubber.activate()
        wrapper.update_reward(JOB_ARN, TRAJECTORY_ID, [0.85, 0.92])
        stubber.deactivate()
        stubber.assert_no_pending_responses()


# ===========================================================================
# UpdateReward – error (ValidationException)
# ===========================================================================
class TestUpdateRewardError:
    def test_update_reward_validation_exception(self):
        wrapper, stubber = _make_wrapper_and_stubber()

        stubber.add_client_error(
            "update_reward",
            service_error_code="ValidationException",
            service_message="Number of rewards does not match number of turns.",
            expected_params={
                "JobArn": JOB_ARN,
                "TrajectoryId": TRAJECTORY_ID,
                "Rewards": [0.85, 0.92],
            },
        )

        stubber.activate()
        with pytest.raises(ClientError) as exc_info:
            wrapper.update_reward(JOB_ARN, TRAJECTORY_ID, [0.85, 0.92])
        stubber.deactivate()

        assert exc_info.value.response["Error"]["Code"] == "ValidationException"
        stubber.assert_no_pending_responses()
