# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

"""
Hello Amazon Connect — Minimal example that lists Amazon Connect instances
to verify connectivity to the service.
"""

import logging

import boto3
from botocore.exceptions import ClientError

logger = logging.getLogger(__name__)


# snippet-start:[python.example_code.connect.Hello]
def hello_connect() -> None:
    """
    Calls ListInstances to verify connectivity to Amazon Connect and prints
    each instance's ID, alias, and status.
    """
    connect_client = boto3.client("connect")
    try:
        paginator = connect_client.get_paginator("list_instances")
        print("Amazon Connect instances:\n")
        instance_count = 0
        for page in paginator.paginate():
            for instance in page.get("InstanceSummaryList", list()):
                instance_count += 1
                instance_id = instance.get("Id", "N/A")
                alias = instance.get("InstanceAlias", "N/A")
                status = instance.get("InstanceStatus", "N/A")
                print(f"  {instance_count}. ID: {instance_id}")
                print(f"     Alias:  {alias}")
                print(f"     Status: {status}\n")
        if instance_count == 0:
            print("No Amazon Connect instances found in this account/region.")
        else:
            print(f"Found {instance_count} instance(s).")
    except ClientError as err:
        if err.response["Error"]["Code"] == "InvalidRequestException":
            logger.error(
                "Invalid request: %s", err.response["Error"]["Message"]
            )
        elif err.response["Error"]["Code"] == "InternalServiceException":
            logger.error(
                "Internal service error: %s",
                err.response["Error"]["Message"],
            )
        raise


# snippet-end:[python.example_code.connect.Hello]


if __name__ == "__main__":
    hello_connect()
