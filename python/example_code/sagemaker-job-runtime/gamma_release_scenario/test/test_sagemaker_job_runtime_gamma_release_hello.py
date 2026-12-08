# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

"""
Unit tests for the SageMaker Job Runtime Hello example.
Uses botocore.stub.Stubber to test the hello_sagemaker_job_runtime function
without making real AWS calls.
"""

import io
import json
from unittest.mock import patch

import boto3
import pytest
from botocore.exceptions import ClientError
from botocore.stub import Stubber
from botocore.response import StreamingBody

from sagemaker_job_runtime_hello import hello_sagemaker_job_runtime


# ---------------------------------------------------------------------------
# Shared fixture values
# ---------------------------------------------------------------------------
JOB_ARN = "arn:aws:sagemaker:us-east-1:123456789012:job/AgentRFT/my-training-job"
TRAJECTORY_ID = "trajectory-hello-unit-test"
PROMPT = "What is reinforcement fine-tuning?"
RESPONSE_BODY_BYTES = json.dumps(
    {"choices": [{"message": {"role": "assistant", "content": "RFT is..."}}]}
).encode("utf-8")


class TestHelloSuccess:
    def test_hello_prints_response(self, capsys):
        """Test that hello_sagemaker_job_runtime prints the model response."""
        client = boto3.client("sagemakerjobruntime", region_name="us-east-1")
        stubber = Stubber(client)

        body_stream = StreamingBody(
            io.BytesIO(RESPONSE_BODY_BYTES), len(RESPONSE_BODY_BYTES)
        )

        # The hello function builds the request body internally from the prompt.
        expected_request_body = json.dumps(
            {"messages": [{"role": "user", "content": PROMPT}]}
        ).encode("utf-8")

        stubber.add_response(
            "sample",
            {
                "Body": body_stream,
                "ContentType": "application/json",
            },
            {
                "JobArn": JOB_ARN,
                "TrajectoryId": TRAJECTORY_ID,
                "Body": expected_request_body,
            },
        )

        stubber.activate()

        # Patch boto3.client so hello_sagemaker_job_runtime uses our stubbed client.
        with patch("sagemaker_job_runtime_hello.boto3.client", return_value=client):
            hello_sagemaker_job_runtime(JOB_ARN, TRAJECTORY_ID, PROMPT)

        stubber.deactivate()

        captured = capsys.readouterr()
        assert "application/json" in captured.out
        assert "RFT is..." in captured.out
        stubber.assert_no_pending_responses()


class TestHelloError:
    def test_hello_raises_client_error(self):
        """Test that hello_sagemaker_job_runtime raises on ClientError."""
        client = boto3.client("sagemakerjobruntime", region_name="us-east-1")
        stubber = Stubber(client)

        expected_request_body = json.dumps(
            {"messages": [{"role": "user", "content": PROMPT}]}
        ).encode("utf-8")

        stubber.add_client_error(
            "sample",
            service_error_code="ValidationException",
            service_message="Invalid request.",
            expected_params={
                "JobArn": JOB_ARN,
                "TrajectoryId": TRAJECTORY_ID,
                "Body": expected_request_body,
            },
        )

        stubber.activate()

        with patch("sagemaker_job_runtime_hello.boto3.client", return_value=client):
            with pytest.raises(ClientError) as exc_info:
                hello_sagemaker_job_runtime(JOB_ARN, TRAJECTORY_ID, PROMPT)

        stubber.deactivate()

        assert exc_info.value.response["Error"]["Code"] == "ValidationException"
        stubber.assert_no_pending_responses()
