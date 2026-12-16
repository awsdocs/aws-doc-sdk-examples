# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

"""
Purpose
    Demonstrates cross-account S3 data access using Amazon S3 Access Grants
    with the InstanceScope parameter.

    This scenario walks through the following steps:
    1. Create an S3 Access Grants instance in Account A.
    2. Register an S3 data location in Account A.
    3. Configure a cross-account resource policy on the Access Grants instance.
    4. Create an access grant for Account B's IAM principal.
    5. List cross-account access grants from Account B using InstanceScope.
    6. Obtain temporary credentials using GetDataAccess with InstanceScope.
    7. Access S3 data using the temporary credentials.
    8. Clean up all resources in reverse dependency order.
"""

# snippet-start:[python.example_code.s3-control.CrossAccountAccessGrantsScenario]
import json
import logging
import sys

import boto3
from botocore.exceptions import ClientError

from s3_control_access_grants_wrapper import S3AccessGrantsWrapper

logger = logging.getLogger(__name__)


class CrossAccountAccessGrantsScenario:
    """Runs a scenario demonstrating cross-account S3 Access Grants."""

    def __init__(
        self,
        wrapper: S3AccessGrantsWrapper,
        s3_client=None,
    ):
        """
        Initializes the scenario.

        :param wrapper: An S3AccessGrantsWrapper that wraps S3 Control operations.
        :param s3_client: An optional S3 client for verifying data access.
        """
        self.wrapper = wrapper
        self.s3_client = s3_client or boto3.client("s3")
        self.access_grants_instance_arn = None
        self.access_grants_location_id = None
        self.access_grant_id = None

    def run_scenario(
        self,
        account_a_id: str,
        account_b_id: str,
        bucket_name: str,
        iam_role_arn: str,
        grantee_arn: str,
        s3_prefix: str = "",
        grant_permission: str = "READ",
    ) -> None:
        """
        Runs the cross-account access grants scenario.

        :param account_a_id: The 12-digit AWS account ID of the grantor
                             (Account A).
        :param account_b_id: The 12-digit AWS account ID of the grantee
                             (Account B).
        :param bucket_name: The S3 bucket name in Account A.
        :param iam_role_arn: The ARN of the IAM role in Account A for
                             Access Grants credential vending.
        :param grantee_arn: The ARN of the IAM principal in Account B.
        :param s3_prefix: Optional S3 prefix within the bucket for the grant.
        :param grant_permission: The permission to grant (READ, WRITE, or
                                 READWRITE).
        """
        print("-" * 68)
        print("Welcome to the Amazon S3 Access Grants Cross-Account Scenario!")
        print("-" * 68)

        try:
            # Step 1: Create an Access Grants instance in Account A.
            print("\nStep 1: Creating an S3 Access Grants instance in Account A...")
            instance_response = self.wrapper.create_access_grants_instance(
                account_id=account_a_id
            )
            self.access_grants_instance_arn = instance_response.get(
                "AccessGrantsInstanceArn", ""
            )
            print(
                f"  Access Grants instance created: "
                f"{self.access_grants_instance_arn}"
            )

            # Step 2: Register a data location in Account A.
            location_scope = f"s3://{bucket_name}"
            if s3_prefix:
                location_scope = f"s3://{bucket_name}/{s3_prefix}"
            print(
                f"\nStep 2: Registering data location '{location_scope}' "
                f"in Account A..."
            )
            location_response = self.wrapper.create_access_grants_location(
                account_id=account_a_id,
                location_scope=location_scope,
                iam_role_arn=iam_role_arn,
            )
            self.access_grants_location_id = location_response.get(
                "AccessGrantsLocationId", ""
            )
            print(
                f"  Location registered with ID: "
                f"{self.access_grants_location_id}"
            )

            # Step 3: Configure a cross-account resource policy.
            print(
                "\nStep 3: Attaching a cross-account resource policy "
                "to the Access Grants instance..."
            )
            resource_policy = json.dumps(
                {
                    "Version": "2012-10-17",
                    "Statement": [
                        {
                            "Sid": "AllowCrossAccountAccessGrants",
                            "Effect": "Allow",
                            "Principal": {"AWS": account_b_id},
                            "Action": [
                                "s3:ListCallerAccessGrants",
                                "s3:GetDataAccess",
                                "s3:ListAccessGrants",
                                "s3:ListAccessGrantsLocations",
                            ],
                            "Resource": self.access_grants_instance_arn,
                        }
                    ],
                }
            )
            policy_response = (
                self.wrapper.put_access_grants_instance_resource_policy(
                    account_id=account_a_id,
                    policy=resource_policy,
                )
            )
            print("  Resource policy applied successfully.")

            # Step 4: Create an access grant for Account B.
            print(
                f"\nStep 4: Creating an access grant for Account B's "
                f"principal ({grantee_arn})..."
            )
            grant_response = self.wrapper.create_access_grant(
                account_id=account_a_id,
                access_grants_location_id=self.access_grants_location_id,
                grantee_arn=grantee_arn,
                permission=grant_permission,
            )
            self.access_grant_id = grant_response.get("AccessGrantId", "")
            grant_scope = grant_response.get("GrantScope", "")
            print(f"  Access grant created: {self.access_grant_id}")
            print(f"  Grant scope: {grant_scope}")

            # Step 5: List cross-account access grants from Account B.
            print(
                "\nStep 5: Listing cross-account access grants using "
                "InstanceScope='ALL'..."
            )
            grants = self.wrapper.list_caller_access_grants(
                account_id=account_a_id,
                instance_scope="ALL",
            )
            if grants:
                print(f"  Found {len(grants)} grant(s):")
                for grant in grants:
                    print(
                        f"    - Scope: {grant.get('GrantScope', 'N/A')}, "
                        f"Permission: {grant.get('Permission', 'N/A')}"
                    )
            else:
                print(
                    "  No grants found. The grantee principal may need to "
                    "make this call."
                )

            # Step 6: Obtain temporary credentials using GetDataAccess.
            target_uri = location_scope
            print(
                f"\nStep 6: Requesting temporary credentials for target "
                f"'{target_uri}' with InstanceScope='ALL'..."
            )
            data_access_response = self.wrapper.get_data_access(
                account_id=account_a_id,
                target=target_uri,
                permission=grant_permission,
                instance_scope="ALL",
            )
            credentials = data_access_response.get("Credentials", dict())
            matched_target = data_access_response.get(
                "MatchedGrantTarget", ""
            )
            if credentials:
                print("  Temporary credentials obtained successfully.")
                print(f"  Matched grant target: {matched_target}")
                print(
                    f"  Access Key ID: "
                    f"{credentials.get('AccessKeyId', 'N/A')[:10]}..."
                )
                print(
                    f"  Expiration: "
                    f"{credentials.get('Expiration', 'N/A')}"
                )
            else:
                print("  No credentials returned.")

            # Step 7: Access S3 data using temporary credentials.
            print("\nStep 7: Verifying S3 data access with vended credentials...")
            if credentials.get("AccessKeyId"):
                try:
                    temp_s3 = boto3.client(
                        "s3",
                        aws_access_key_id=credentials["AccessKeyId"],
                        aws_secret_access_key=credentials["SecretAccessKey"],
                        aws_session_token=credentials["SessionToken"],
                    )
                    response = temp_s3.list_objects_v2(
                        Bucket=bucket_name, MaxKeys=5
                    )
                    objects = response.get("Contents", list())
                    if objects:
                        print(f"  Listed {len(objects)} object(s) from the bucket:")
                        for obj in objects:
                            print(f"    - {obj['Key']}")
                    else:
                        print("  Bucket is empty or no objects match the prefix.")
                except ClientError as error:
                    logger.warning(
                        "Could not access S3 data with vended credentials: %s",
                        error,
                    )
                    print(
                        f"  Could not list objects (expected if the grant scope "
                        f"does not cover the full bucket): {error}"
                    )
            else:
                print("  Skipping — no valid credentials available.")

            print("\n" + "=" * 68)
            print("Scenario completed successfully!")
            print("=" * 68)

        finally:
            # Step 8: Clean up all resources in reverse dependency order.
            print("\nStep 8: Cleaning up resources...")
            self._cleanup(account_a_id)
            print("Cleanup complete.")

    def _cleanup(self, account_id: str) -> None:
        """
        Cleans up Access Grants resources in the correct dependency order.

        :param account_id: The 12-digit AWS account ID of Account A.
        """
        # 1. Delete the access grant.
        if self.access_grant_id:
            try:
                self.wrapper.delete_access_grant(
                    account_id=account_id,
                    access_grant_id=self.access_grant_id,
                )
                print(f"  Deleted access grant: {self.access_grant_id}")
            except ClientError as error:
                logger.warning(
                    "Failed to delete access grant %s: %s",
                    self.access_grant_id,
                    error,
                )
                print(
                    f"  Warning: could not delete access grant "
                    f"{self.access_grant_id}: {error}"
                )

        # 2. Delete the registered location.
        if self.access_grants_location_id:
            try:
                self.wrapper.delete_access_grants_location(
                    account_id=account_id,
                    access_grants_location_id=self.access_grants_location_id,
                )
                print(
                    f"  Deleted location: {self.access_grants_location_id}"
                )
            except ClientError as error:
                logger.warning(
                    "Failed to delete location %s: %s",
                    self.access_grants_location_id,
                    error,
                )
                print(
                    f"  Warning: could not delete location "
                    f"{self.access_grants_location_id}: {error}"
                )

        # 3. Delete the Access Grants instance.
        if self.access_grants_instance_arn:
            try:
                self.wrapper.delete_access_grants_instance(
                    account_id=account_id
                )
                print("  Deleted Access Grants instance.")
            except ClientError as error:
                logger.warning(
                    "Failed to delete Access Grants instance: %s", error
                )
                print(
                    f"  Warning: could not delete Access Grants instance: "
                    f"{error}"
                )


def main():
    """Entry point for the cross-account access grants scenario."""
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")

    print("Amazon S3 Access Grants — Cross-Account Scenario\n")
    print(
        "This scenario demonstrates how to configure cross-account access "
        "using S3 Access Grants with the InstanceScope parameter.\n"
    )

    account_a_id = input("Enter Account A (grantor) AWS account ID: ").strip()
    account_b_id = input("Enter Account B (grantee) AWS account ID: ").strip()
    bucket_name = input(
        "Enter the S3 bucket name in Account A: "
    ).strip()
    iam_role_arn = input(
        "Enter the IAM role ARN in Account A for Access Grants: "
    ).strip()
    grantee_arn = input(
        "Enter the grantee IAM principal ARN in Account B: "
    ).strip()
    s3_prefix = input(
        "Enter an optional S3 prefix (or press Enter to skip): "
    ).strip()

    wrapper = S3AccessGrantsWrapper.from_client()
    scenario = CrossAccountAccessGrantsScenario(wrapper=wrapper)
    scenario.run_scenario(
        account_a_id=account_a_id,
        account_b_id=account_b_id,
        bucket_name=bucket_name,
        iam_role_arn=iam_role_arn,
        grantee_arn=grantee_arn,
        s3_prefix=s3_prefix,
        grant_permission="READ",
    )


if __name__ == "__main__":
    main()
# snippet-end:[python.example_code.s3-control.CrossAccountAccessGrantsScenario]
