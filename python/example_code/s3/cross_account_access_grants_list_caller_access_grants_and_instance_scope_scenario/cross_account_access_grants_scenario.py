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
    4. Create an access grant for Account B's IAM role.
    5. As Account B, list the caller's access grants using InstanceScope.
    6. As Account B, get temporary credentials using GetDataAccess with
       InstanceScope.
    7. Read the shared S3 data using the temporary credentials.
    8. Clean up all resources in reverse dependency order.

    The resources the scenario needs (a bucket, a data access role, and a
    grantee role) are created with the AWS CloudFormation template in
    setup.yaml. When both roles are in the same account, one account plays
    both Account A and Account B.
"""

# snippet-start:[python.example_code.s3-control.CrossAccountAccessGrantsScenario]
import json
import logging
import os

import boto3
from botocore.exceptions import ClientError, WaiterError

from s3_control_access_grants_wrapper import S3AccessGrantsWrapper

logger = logging.getLogger(__name__)

STACK_NAME = "s3-access-grants-scenario"
TEMPLATE_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "setup.yaml")
SHARED_PREFIX = "shared-data/"
SHARED_OBJECT_KEY = f"{SHARED_PREFIX}hello.txt"
SHARED_OBJECT_BODY = b"Hello from S3 Access Grants!"


class CrossAccountAccessGrantsScenario:
    """Runs a scenario demonstrating cross-account S3 Access Grants."""

    def __init__(
        self,
        wrapper: S3AccessGrantsWrapper,
        s3_client,
        sts_client,
        cfn_client=None,
    ):
        """
        :param wrapper: An S3AccessGrantsWrapper for Account A's credentials.
        :param s3_client: A Boto3 Amazon S3 client for Account A's credentials.
        :param sts_client: A Boto3 AWS STS client, used to assume the grantee role.
        :param cfn_client: A Boto3 AWS CloudFormation client, used to deploy and
                           delete the resource stack.
        """
        self.wrapper = wrapper
        self.s3_client = s3_client
        self.sts_client = sts_client
        self.cfn_client = cfn_client
        self.stack_name = None
        self.stack_deployed = False
        self.access_grants_instance_arn = None
        self.access_grants_location_id = None
        self.access_grant_id = None
        self.object_uploaded = False

    def deploy_stack(self, stack_name: str = STACK_NAME) -> dict:
        """
        Deploys the CloudFormation stack that holds the scenario's resources.
        A stack that already exists is reused and is not deleted at the end.

        :param stack_name: The name of the stack.
        :return: A dict that maps the stack output keys to their values.
        """
        self.stack_name = stack_name
        try:
            with open(TEMPLATE_PATH, encoding="utf-8") as template_file:
                template_body = template_file.read()
            self.cfn_client.create_stack(
                StackName=stack_name,
                TemplateBody=template_body,
                Capabilities=["CAPABILITY_IAM"],
            )
            self.stack_deployed = True
            print(f"Deploying stack '{stack_name}'. This takes about a minute...")
            waiter = self.cfn_client.get_waiter("stack_create_complete")
            waiter.wait(StackName=stack_name)
        except ClientError as error:
            if error.response["Error"]["Code"] != "AlreadyExistsException":
                logger.error("Couldn't create stack %s: %s", stack_name, error)
                raise
            print(f"Stack '{stack_name}' already exists. Reusing it.")
        except WaiterError as error:
            logger.error("Stack %s failed to deploy: %s", stack_name, error)
            raise
        return self.get_stack_outputs(stack_name)

    def get_stack_outputs(self, stack_name: str) -> dict:
        """
        Gets the outputs of a CloudFormation stack.

        :param stack_name: The name of the stack.
        :return: A dict that maps the stack output keys to their values.
        """
        try:
            response = self.cfn_client.describe_stacks(StackName=stack_name)
        except ClientError as error:
            logger.error("Couldn't describe stack %s: %s", stack_name, error)
            raise
        outputs = response["Stacks"][0].get("Outputs", [])
        return {output["OutputKey"]: output["OutputValue"] for output in outputs}

    def delete_stack(self) -> None:
        """Deletes the CloudFormation stack if this run created it."""
        if not self.stack_deployed:
            return
        try:
            self.cfn_client.delete_stack(StackName=self.stack_name)
            waiter = self.cfn_client.get_waiter("stack_delete_complete")
            waiter.wait(StackName=self.stack_name)
            print(f"Deleted stack '{self.stack_name}'.")
        except (ClientError, WaiterError) as error:
            logger.error("Couldn't delete stack %s: %s", self.stack_name, error)
            raise

    def _create_grantee_wrapper(self, grantee_role_arn: str) -> S3AccessGrantsWrapper:
        """
        Assumes the grantee role and creates a wrapper that uses its credentials.
        This is how the scenario acts as Account B.

        :param grantee_role_arn: The ARN of the grantee IAM role.
        :return: An S3AccessGrantsWrapper that signs requests as the grantee.
        """
        try:
            response = self.sts_client.assume_role(
                RoleArn=grantee_role_arn, RoleSessionName="AccessGrantsGrantee"
            )
        except ClientError as error:
            logger.error("Couldn't assume role %s: %s", grantee_role_arn, error)
            raise
        credentials = response["Credentials"]
        region = self.wrapper.s3_control_client.meta.region_name
        grantee_client = boto3.client(
            "s3control",
            region_name=region,
            aws_access_key_id=credentials["AccessKeyId"],
            aws_secret_access_key=credentials["SecretAccessKey"],
            aws_session_token=credentials["SessionToken"],
        )
        return S3AccessGrantsWrapper(grantee_client)

    def run_scenario(
        self,
        account_a_id: str,
        bucket_name: str,
        data_access_role_arn: str,
        grantee_role_arn: str,
        grant_permission: str = "READ",
    ) -> None:
        """
        Runs the cross-account access grants scenario.

        :param account_a_id: The 12-digit AWS account ID of the grantor
                             (Account A), which owns the bucket.
        :param bucket_name: The S3 bucket name in Account A.
        :param data_access_role_arn: The ARN of the IAM role in Account A that
                                     S3 Access Grants assumes to vend credentials.
        :param grantee_role_arn: The ARN of the IAM role in Account B that
                                 receives the grant.
        :param grant_permission: The permission to grant (READ, WRITE, or
                                 READWRITE).
        """
        account_b_id = grantee_role_arn.split(":")[4]
        location_scope = f"s3://{bucket_name}"

        print("-" * 88)
        print("Welcome to the Amazon S3 Access Grants cross-account scenario!")
        print("-" * 88)

        try:
            print(f"\nUploading a sample object to s3://{bucket_name}/...")
            self.s3_client.put_object(
                Bucket=bucket_name, Key=SHARED_OBJECT_KEY, Body=SHARED_OBJECT_BODY
            )
            self.object_uploaded = True

            print("\nStep 1: Creating an S3 Access Grants instance in Account A...")
            instance_response = self.wrapper.create_access_grants_instance(
                account_id=account_a_id
            )
            self.access_grants_instance_arn = instance_response[
                "AccessGrantsInstanceArn"
            ]
            print(f"  Created instance: {self.access_grants_instance_arn}")

            print(f"\nStep 2: Registering the location '{location_scope}'...")
            location_response = self.wrapper.create_access_grants_location(
                account_id=account_a_id,
                location_scope=location_scope,
                iam_role_arn=data_access_role_arn,
            )
            self.access_grants_location_id = location_response["AccessGrantsLocationId"]
            print(f"  Registered location: {self.access_grants_location_id}")

            print(
                f"\nStep 3: Allowing account {account_b_id} to call the instance "
                "with a resource policy..."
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
            policy_response = self.wrapper.put_access_grants_instance_resource_policy(
                account_id=account_a_id, policy=resource_policy
            )
            print(f"  Applied policy:\n{policy_response['Policy']}")

            print(f"\nStep 4: Creating a grant for {grantee_role_arn}...")
            grant_response = self.wrapper.create_access_grant(
                account_id=account_a_id,
                access_grants_location_id=self.access_grants_location_id,
                grantee_arn=grantee_role_arn,
                permission=grant_permission,
                s3_sub_prefix=f"{SHARED_PREFIX}*",
            )
            self.access_grant_id = grant_response["AccessGrantId"]
            print(f"  Created grant {self.access_grant_id}")
            print(f"  Grant scope: {grant_response['GrantScope']}")

            print("\nAssuming the grantee role to act as Account B...")
            grantee_wrapper = self._create_grantee_wrapper(grantee_role_arn)

            print("\nStep 5: Listing grants with InstanceScope='ALL' as Account B...")
            grants = grantee_wrapper.list_caller_access_grants(
                account_id=account_a_id, instance_scope="ALL"
            )
            print(f"  Found {len(grants)} grant(s):")
            for grant in grants:
                print(
                    f"    - {grant['GrantScope']} ({grant['Permission']}) "
                    f"from {grant.get('AccessGrantsInstanceArn', 'unknown instance')}"
                )

            target = f"{location_scope}/{SHARED_OBJECT_KEY}"
            print(
                f"\nStep 6: Getting credentials for '{target}' with "
                "InstanceScope='ALL' as Account B..."
            )
            data_access = grantee_wrapper.get_data_access(
                account_id=account_a_id,
                target=target,
                permission=grant_permission,
                instance_scope="ALL",
            )
            credentials = data_access["Credentials"]
            print(f"  Matched grant target: {data_access['MatchedGrantTarget']}")
            print(f"  Credentials expire at: {credentials['Expiration']}")

            print("\nStep 7: Reading the shared object with the vended credentials...")
            vended_s3 = boto3.client(
                "s3",
                aws_access_key_id=credentials["AccessKeyId"],
                aws_secret_access_key=credentials["SecretAccessKey"],
                aws_session_token=credentials["SessionToken"],
            )
            body = vended_s3.get_object(Bucket=bucket_name, Key=SHARED_OBJECT_KEY)[
                "Body"
            ].read()
            print(f"  Object content: {body.decode('utf-8')}")

            print("\nScenario completed successfully.")
        finally:
            print("\nStep 8: Cleaning up resources...")
            self._cleanup(account_a_id, bucket_name)
            print("Cleanup complete.")

    def _cleanup(self, account_id: str, bucket_name: str) -> None:
        """
        Cleans up Access Grants resources in reverse dependency order. Each step
        logs a failure and continues, so later resources are still deleted.

        :param account_id: The 12-digit AWS account ID of Account A.
        :param bucket_name: The S3 bucket that holds the sample object.
        """
        if self.access_grant_id:
            try:
                self.wrapper.delete_access_grant(account_id, self.access_grant_id)
                print(f"  Deleted grant {self.access_grant_id}")
            except ClientError as error:
                logger.error("Couldn't delete grant: %s", error)
                print(f"  Couldn't delete grant {self.access_grant_id}.")
        if self.access_grants_location_id:
            try:
                self.wrapper.delete_access_grants_location(
                    account_id, self.access_grants_location_id
                )
                print(f"  Deleted location {self.access_grants_location_id}")
            except ClientError as error:
                logger.error("Couldn't delete location: %s", error)
                print(f"  Couldn't delete location {self.access_grants_location_id}.")
        if self.access_grants_instance_arn:
            try:
                self.wrapper.delete_access_grants_instance(account_id)
                print("  Deleted the Access Grants instance.")
            except ClientError as error:
                logger.error("Couldn't delete instance: %s", error)
                print("  Couldn't delete the Access Grants instance.")
        if self.object_uploaded:
            try:
                self.s3_client.delete_object(Bucket=bucket_name, Key=SHARED_OBJECT_KEY)
                print(f"  Deleted object {SHARED_OBJECT_KEY}")
            except ClientError as error:
                logger.error("Couldn't delete %s: %s", SHARED_OBJECT_KEY, error)
                print(f"  Couldn't delete object {SHARED_OBJECT_KEY}.")


def main():
    """Deploys the resource stack, runs the scenario, and offers to delete the stack."""
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")

    print("Amazon S3 Access Grants - cross-account scenario\n")
    print(
        "This scenario deploys a CloudFormation stack with a bucket and two IAM "
        "roles, then walks through cross-account access with S3 Access Grants."
    )

    scenario = CrossAccountAccessGrantsScenario(
        S3AccessGrantsWrapper.from_client(),
        boto3.client("s3"),
        boto3.client("sts"),
        boto3.client("cloudformation"),
    )
    outputs = scenario.deploy_stack()
    account_id = scenario.sts_client.get_caller_identity()["Account"]
    try:
        scenario.run_scenario(
            account_a_id=account_id,
            bucket_name=outputs["BucketName"],
            data_access_role_arn=outputs["DataAccessRoleArn"],
            grantee_role_arn=outputs["GranteeRoleArn"],
        )
    finally:
        if scenario.stack_deployed:
            answer = input(f"\nDelete the stack '{scenario.stack_name}'? (y/n) ")
            if answer.strip().lower() == "y":
                scenario.delete_stack()
            else:
                print(f"Stack '{scenario.stack_name}' was left in place.")


if __name__ == "__main__":
    main()
# snippet-end:[python.example_code.s3-control.CrossAccountAccessGrantsScenario]
