# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

"""
Hello Amazon Connect — Minimal standalone example that lists Amazon Connect
instances in the caller's account to verify connectivity and permissions.
"""

import logging

import boto3
from botocore.exceptions import ClientError

logger = logging.getLogger(__name__)


# snippet-start:[python.example_code.connect.Hello]
def hello_connect() -> None:
    """
    Lists Amazon Connect instances to confirm that the caller has valid
    credentials and appropriate IAM permissions for the Connect service.

    This example uses the ListInstances API, which returns active,
    in-progress, and recently failed instances.
    """
    connect_client = boto3.client("connect")

    try:
        paginator = connect_client.get_paginator("list_instances")
        instances = list()
        for page in paginator.paginate():
            instances.extend(page.get("InstanceSummaryList", list()))

        print("Hello, Amazon Connect! Let's list your instances:\n")
        if not instances:
            print("  No Amazon Connect instances found in this account/region.")
        else:
            for inst in instances:
                alias = inst.get("InstanceAlias", "N/A")
                inst_id = inst.get("Id", "N/A")
                status = inst.get("InstanceStatus", "N/A")
                print(f"  Instance: {alias}  ID: {inst_id}  Status: {status}")
        print(f"\nTotal instances: {len(instances)}")
    except ClientError as err:
        logger.error(
            "Failed to list Connect instances: %s",
            err.response["Error"]["Message"],
        )
        raise


# snippet-end:[python.example_code.connect.Hello]


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    hello_connect()
