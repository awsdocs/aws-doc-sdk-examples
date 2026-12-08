# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

"""
Unit tests for ses_generate_smtp_credentials.py.

The accepted Regions must match the Amazon SES SMTP endpoints listed at
https://docs.aws.amazon.com/general/latest/gr/ses.html.
"""

import base64

import pytest

import ses_generate_smtp_credentials as smtp_credentials

SECRET = "wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY"


@pytest.mark.parametrize(
    "region",
    [
        "us-east-1",  # Already supported before #8278.
        "us-west-1",
        "ap-northeast-3",
        "eu-west-3",
    ],
)
def test_regions_with_smtp_endpoints_are_accepted(region):
    password = smtp_credentials.calculate_key(SECRET, region)

    decoded = base64.b64decode(password)
    assert len(decoded) == 33
    assert decoded[0] == smtp_credentials.VERSION


def test_milan_has_no_smtp_endpoint():
    assert "eu-south-1" not in smtp_credentials.SMTP_REGIONS
    with pytest.raises(ValueError):
        smtp_credentials.calculate_key(SECRET, "eu-south-1")


def test_password_depends_on_region():
    assert smtp_credentials.calculate_key(
        SECRET, "eu-west-1"
    ) != smtp_credentials.calculate_key(SECRET, "eu-west-3")
