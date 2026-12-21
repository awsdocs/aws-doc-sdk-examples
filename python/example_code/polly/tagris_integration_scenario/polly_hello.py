# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

"""
Hello Amazon Polly — verifies connectivity by calling DescribeVoices.

Demonstrates basic usage of the Amazon Polly API by listing available voices.
"""

import logging

import boto3
from botocore.exceptions import ClientError

logger = logging.getLogger(__name__)


# snippet-start:[python.example_code.polly.Hello]
def hello_polly() -> None:
    """
    Verifies connectivity to Amazon Polly by calling DescribeVoices
    and printing each voice's details.
    """
    polly_client = boto3.client("polly")
    try:
        response = polly_client.describe_voices(LanguageCode="en-US")
        voices = response.get("Voices", list())
        if voices:
            print(f"Found {len(voices)} voice(s) for en-US:")
            for voice in voices:
                name = voice.get("Name", "N/A")
                voice_id = voice.get("Id", "N/A")
                gender = voice.get("Gender", "N/A")
                lang_code = voice.get("LanguageCode", "N/A")
                engines = ", ".join(voice.get("SupportedEngines", list()))
                print(
                    f"  {name} ({voice_id}) — {gender}, {lang_code}, "
                    f"engines: [{engines}]"
                )
            print("\n✓ Successfully connected to Amazon Polly!")
        else:
            print("No voices returned for en-US.")
    except ClientError as err:
        if err.response["Error"]["Code"] == "ServiceFailureException":
            logger.error(
                "Service failure when calling DescribeVoices: %s",
                err.response["Error"]["Message"],
            )
        raise


# snippet-end:[python.example_code.polly.Hello]


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    hello_polly()
