# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

"""
Unit tests for the Hello Polly program using botocore.stub.Stubber.
Every AWS call is stubbed.
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from unittest.mock import patch

import boto3
import pytest
from botocore.stub import Stubber

from polly_hello import hello_polly

SAMPLE_VOICE = {
    "Gender": "Female",
    "Id": "Joanna",
    "LanguageCode": "en-US",
    "LanguageName": "US English",
    "Name": "Joanna",
    "SupportedEngines": ["neural", "standard"],
}


class TestHelloPolly:
    def test_hello_success(self):
        """Test that hello_polly prints voices when the API succeeds."""
        client = boto3.client("polly", region_name="us-east-1")
        stubber = Stubber(client)
        stubber.add_response(
            "describe_voices",
            {"Voices": [SAMPLE_VOICE]},
            {"LanguageCode": "en-US"},
        )
        stubber.activate()
        with patch("polly_hello.boto3") as mock_boto3:
            mock_boto3.client.return_value = client
            hello_polly()
        stubber.assert_no_pending_responses()
        stubber.deactivate()

    def test_hello_service_failure(self):
        """Test that hello_polly raises on ServiceFailureException."""
        client = boto3.client("polly", region_name="us-east-1")
        stubber = Stubber(client)
        stubber.add_client_error(
            "describe_voices",
            service_error_code="ServiceFailureException",
            service_message="Service failure",
        )
        stubber.activate()
        with patch("polly_hello.boto3") as mock_boto3:
            mock_boto3.client.return_value = client
            with pytest.raises(Exception) as exc_info:
                hello_polly()
            assert (
                exc_info.value.response["Error"]["Code"] == "ServiceFailureException"
            )
        stubber.assert_no_pending_responses()
        stubber.deactivate()

    def test_hello_no_voices(self):
        """Test that hello_polly handles empty voice list."""
        client = boto3.client("polly", region_name="us-east-1")
        stubber = Stubber(client)
        stubber.add_response(
            "describe_voices",
            {"Voices": []},
            {"LanguageCode": "en-US"},
        )
        stubber.activate()
        with patch("polly_hello.boto3") as mock_boto3:
            mock_boto3.client.return_value = client
            hello_polly()
        stubber.assert_no_pending_responses()
        stubber.deactivate()
