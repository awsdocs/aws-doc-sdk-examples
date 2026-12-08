# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

"""
Hello Amazon CloudWatch Logs!

Verifies connectivity to the CloudWatch Logs service by calling DescribeLogGroups
with a limit of 1.
"""

import logging

import boto3
from botocore.exceptions import ClientError

logger = logging.getLogger(__name__)


# snippet-start:[python.example_code.cloudwatch-logs.Hello]
def hello_cloudwatch_logs() -> None:
    """
    Verifies connectivity to Amazon CloudWatch Logs by calling DescribeLogGroups
    with a limit of 1.
    """
    client = boto3.client("logs")
    try:
        response = client.describe_log_groups(limit=1)
        log_groups = response.get("logGroups", list())
        if log_groups:
            print(
                f"Hello, CloudWatch Logs! Log group found: "
                f"{log_groups[0]['logGroupName']}"
            )
        else:
            print(
                "Hello, CloudWatch Logs! The service is reachable, but no"
                " log groups were found."
            )
    except ClientError as error:
        logger.error("CloudWatch Logs service call failed: %s", error)
        raise


if __name__ == "__main__":
    hello_cloudwatch_logs()
# snippet-end:[python.example_code.cloudwatch-logs.Hello]
