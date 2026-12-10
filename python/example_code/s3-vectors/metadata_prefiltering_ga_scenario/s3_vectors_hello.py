# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

"""
Hello Amazon S3 Vectors!

A minimal example that verifies the caller can connect to the Amazon S3 Vectors
service. It calls ListVectorBuckets, which returns all vector buckets owned by
the authenticated sender. This confirms that credentials and permissions are
configured correctly.
"""

import logging

import boto3
from botocore.exceptions import ClientError

logger = logging.getLogger(__name__)


# snippet-start:[python.example_code.s3vectors.Hello]
def hello_s3_vectors(s3vectors_client):
    """
    Lists all vector buckets owned by the caller using ListVectorBuckets.
    Use this to verify your credentials and Amazon S3 Vectors access.

    :param s3vectors_client: A Boto3 Amazon S3 Vectors client.
    """
    try:
        all_buckets = list()
        params = dict()
        while True:
            response = s3vectors_client.list_vector_buckets(**params)
            all_buckets.extend(response.get("vectorBuckets", list()))
            next_token = response.get("nextToken")
            if not next_token:
                break
            params["nextToken"] = next_token

        print("Hello, Amazon S3 Vectors! You have %d vector bucket(s):" % len(all_buckets))
        for bucket in all_buckets:
            print("  - %s (ARN: %s)" % (bucket["vectorBucketName"], bucket["vectorBucketArn"]))
        if not all_buckets:
            print("  (No vector buckets found in this Region.)")

    except ClientError as err:
        logger.error(
            "Error calling ListVectorBuckets: %s", err.response["Error"]["Message"]
        )
        raise


if __name__ == "__main__":
    hello_s3_vectors(boto3.client("s3vectors"))
# snippet-end:[python.example_code.s3vectors.Hello]
