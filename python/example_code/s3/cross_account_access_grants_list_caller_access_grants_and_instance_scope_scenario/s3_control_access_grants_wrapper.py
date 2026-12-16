# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

"""
Purpose
    Wraps Amazon S3 Control Access Grants operations for the
    cross-account access grants scenario.
"""

import json
import logging
from typing import Optional

import boto3
from botocore.exceptions import ClientError

logger = logging.getLogger(__name__)


# snippet-start:[python.example_code.s3-control.S3AccessGrantsWrapper.decl]
class S3AccessGrantsWrapper:
    """Encapsulates Amazon S3 Control Access Grants operations."""

    def __init__(self, s3_control_client):
        """
        Initializes the S3AccessGrantsWrapper with an S3 Control client.

        :param s3_control_client: A Boto3 S3 Control client.
        """
        self.s3_control_client = s3_control_client

    @classmethod
    def from_client(cls):
        """
        Creates an S3AccessGrantsWrapper instance using a default Boto3 client.

        :return: An initialized S3AccessGrantsWrapper instance.
        """
        s3_control_client = boto3.client("s3control")
        return cls(s3_control_client)

    # snippet-end:[python.example_code.s3-control.S3AccessGrantsWrapper.decl]

    # snippet-start:[python.example_code.s3-control.CreateAccessGrantsInstance]
    def create_access_grants_instance(self, account_id: str) -> dict:
        """
        Creates an S3 Access Grants instance for the specified account.

        :param account_id: The 12-digit AWS account ID.
        :return: A dict containing AccessGrantsInstanceId,
                 AccessGrantsInstanceArn, and CreatedAt.
        :raises ClientError: If the API call fails (e.g.,
                 AccessGrantsInstanceAlreadyExists).
        """
        try:
            response = self.s3_control_client.create_access_grants_instance(
                AccountId=account_id
            )
            instance_arn = response.get("AccessGrantsInstanceArn", "")
            logger.info(
                "Created Access Grants instance: %s", instance_arn
            )
            return response
        except ClientError as error:
            if error.response["Error"]["Code"] == "AccessGrantsInstanceAlreadyExists":
                logger.error(
                    "Access Grants instance already exists in this Region "
                    "for account %s.",
                    account_id,
                )
            raise
    # snippet-end:[python.example_code.s3-control.CreateAccessGrantsInstance]

    # snippet-start:[python.example_code.s3-control.CreateAccessGrantsLocation]
    def create_access_grants_location(
        self, account_id: str, location_scope: str, iam_role_arn: str
    ) -> dict:
        """
        Registers an S3 data location in the Access Grants instance.

        :param account_id: The 12-digit AWS account ID.
        :param location_scope: The S3 URI of the data location
                               (e.g., s3://my-bucket/prefix/).
        :param iam_role_arn: The ARN of the IAM role that S3 Access Grants
                             assumes to vend temporary credentials.
        :return: A dict containing AccessGrantsLocationId,
                 AccessGrantsLocationArn, LocationScope, IAMRoleArn, and
                 CreatedAt.
        :raises ClientError: If the API call fails (e.g.,
                 AccessGrantsLocationAlreadyExistsError).
        """
        try:
            response = self.s3_control_client.create_access_grants_location(
                AccountId=account_id,
                LocationScope=location_scope,
                IAMRoleArn=iam_role_arn,
            )
            location_id = response.get("AccessGrantsLocationId", "")
            logger.info(
                "Created Access Grants location '%s' with ID: %s",
                location_scope,
                location_id,
            )
            return response
        except ClientError as error:
            if (
                error.response["Error"]["Code"]
                == "AccessGrantsLocationAlreadyExistsError"
            ):
                logger.error(
                    "Access Grants location '%s' already exists for "
                    "account %s.",
                    location_scope,
                    account_id,
                )
            raise
    # snippet-end:[python.example_code.s3-control.CreateAccessGrantsLocation]

    # snippet-start:[python.example_code.s3-control.PutAccessGrantsInstanceResourcePolicy]
    def put_access_grants_instance_resource_policy(
        self, account_id: str, policy: str
    ) -> dict:
        """
        Attaches a resource policy to the Access Grants instance to allow
        cross-account API calls.

        :param account_id: The 12-digit AWS account ID of the grantor.
        :param policy: A JSON string representing the resource policy document.
        :return: A dict containing Policy, Organization, and CreatedAt.
        :raises ClientError: If the API call fails (e.g.,
                 InvalidResourcePolicy).
        """
        try:
            response = (
                self.s3_control_client.put_access_grants_instance_resource_policy(
                    AccountId=account_id,
                    Policy=policy,
                )
            )
            logger.info(
                "Set resource policy on Access Grants instance for account %s.",
                account_id,
            )
            return response
        except ClientError as error:
            if error.response["Error"]["Code"] == "InvalidResourcePolicy":
                logger.error(
                    "The resource policy is malformed or contains invalid "
                    "permissions. Validate the JSON syntax, principal, "
                    "actions, and resource ARN."
                )
            raise
    # snippet-end:[python.example_code.s3-control.PutAccessGrantsInstanceResourcePolicy]

    # snippet-start:[python.example_code.s3-control.CreateAccessGrant]
    def create_access_grant(
        self,
        account_id: str,
        access_grants_location_id: str,
        grantee_arn: str,
        permission: str,
        s3_sub_prefix: Optional[str] = None,
    ) -> dict:
        """
        Creates a grant giving a grantee access to S3 data.

        :param account_id: The 12-digit AWS account ID of the grantor.
        :param access_grants_location_id: The registered location ID.
        :param grantee_arn: The ARN of the grantee IAM principal.
        :param permission: One of READ, WRITE, or READWRITE.
        :param s3_sub_prefix: Optional sub-prefix to narrow the grant scope.
        :return: A dict containing AccessGrantId, AccessGrantArn, Grantee,
                 GrantScope, Permission, and CreatedAt.
        :raises ClientError: If the API call fails (e.g.,
                 AccessGrantAlreadyExists).
        """
        try:
            params = dict(
                AccountId=account_id,
                AccessGrantsLocationId=access_grants_location_id,
                Grantee={
                    "GranteeType": "IAM",
                    "GranteeIdentifier": grantee_arn,
                },
                Permission=permission,
            )
            if s3_sub_prefix is not None:
                params["AccessGrantsLocationConfiguration"] = {
                    "S3SubPrefix": s3_sub_prefix
                }
            response = self.s3_control_client.create_access_grant(**params)
            grant_id = response.get("AccessGrantId", "")
            logger.info(
                "Created access grant %s for grantee %s with %s permission.",
                grant_id,
                grantee_arn,
                permission,
            )
            return response
        except ClientError as error:
            if error.response["Error"]["Code"] == "AccessGrantAlreadyExists":
                logger.error(
                    "An access grant with the same parameters already exists "
                    "for account %s.",
                    account_id,
                )
            raise
    # snippet-end:[python.example_code.s3-control.CreateAccessGrant]

    # snippet-start:[python.example_code.s3-control.ListCallerAccessGrants]
    def list_caller_access_grants(
        self,
        account_id: str,
        instance_scope: Optional[str] = None,
        grant_scope: Optional[str] = None,
    ) -> list:
        """
        Lists access grants available to the caller. Uses the InstanceScope
        parameter to include cross-account Access Grants instances.

        :param account_id: The 12-digit AWS account ID of the grantor.
        :param instance_scope: The scope of instances to include.
                               'SELF' for same-account only,
                               'ALL' to include cross-account instances.
        :param grant_scope: Optional S3 path fragment to filter results.
        :return: A list of CallerAccessGrantsEntry dicts, each containing
                 GrantScope, Permission, and optionally ApplicationArn.
        :raises ClientError: If the API call fails (e.g.,
                 AccessGrantsInstanceNotExistsError).
        """
        try:
            grants = list()
            paginator = self.s3_control_client.get_paginator(
                "list_caller_access_grants"
            )
            params = dict(AccountId=account_id)
            if instance_scope is not None:
                params["InstanceScope"] = instance_scope
            if grant_scope is not None:
                params["GrantScope"] = grant_scope
            page_iterator = paginator.paginate(**params)
            for page in page_iterator:
                grants.extend(page.get("CallerAccessGrantsList", list()))
            logger.info(
                "Listed %d caller access grants for account %s.",
                len(grants),
                account_id,
            )
            return grants
        except ClientError as error:
            if (
                error.response["Error"]["Code"]
                == "AccessGrantsInstanceNotExistsError"
            ):
                logger.error(
                    "No Access Grants instance exists for account %s. "
                    "Verify the AccountId and that an instance has been "
                    "created in the correct Region.",
                    account_id,
                )
            raise
    # snippet-end:[python.example_code.s3-control.ListCallerAccessGrants]

    # snippet-start:[python.example_code.s3-control.GetDataAccess]
    def get_data_access(
        self,
        account_id: str,
        target: str,
        permission: str,
        instance_scope: Optional[str] = None,
    ) -> dict:
        """
        Obtains temporary credentials for accessing S3 data through an
        access grant. Uses the InstanceScope parameter for cross-account
        credential vending.

        :param account_id: The 12-digit AWS account ID of the grantor.
        :param target: The S3 URI of the data to access.
        :param permission: One of READ, WRITE, or READWRITE.
        :param instance_scope: The scope of Access Grants instances.
                               'SELF' for same-account, 'ALL' for
                               cross-account.
        :return: A dict containing Credentials (with AccessKeyId,
                 SecretAccessKey, SessionToken, Expiration),
                 MatchedGrantTarget, and Grantee.
        :raises ClientError: If the API call fails (e.g.,
                 AccessGrantsInstanceNotExistsError).
        """
        try:
            params = dict(
                AccountId=account_id,
                Target=target,
                Permission=permission,
            )
            if instance_scope is not None:
                params["InstanceScope"] = instance_scope
            response = self.s3_control_client.get_data_access(**params)
            matched_target = response.get("MatchedGrantTarget", "")
            logger.info(
                "Obtained data access credentials for target '%s' "
                "(matched grant target: '%s').",
                target,
                matched_target,
            )
            return response
        except ClientError as error:
            if (
                error.response["Error"]["Code"]
                == "AccessGrantsInstanceNotExistsError"
            ):
                logger.error(
                    "No Access Grants instance exists for account %s. "
                    "Confirm the instance exists and the resource policy "
                    "allows cross-account access.",
                    account_id,
                )
            raise
    # snippet-end:[python.example_code.s3-control.GetDataAccess]

    # snippet-start:[python.example_code.s3-control.DeleteAccessGrant]
    def delete_access_grant(self, account_id: str, access_grant_id: str) -> None:
        """
        Deletes an access grant.

        :param account_id: The 12-digit AWS account ID.
        :param access_grant_id: The ID of the access grant to delete.
        :raises ClientError: If the API call fails (e.g.,
                 AccessGrantsInstanceNotExistsError).
        """
        try:
            self.s3_control_client.delete_access_grant(
                AccountId=account_id, AccessGrantId=access_grant_id
            )
            logger.info("Deleted access grant: %s", access_grant_id)
        except ClientError as error:
            if (
                error.response["Error"]["Code"]
                == "AccessGrantsInstanceNotExistsError"
            ):
                logger.error(
                    "The Access Grants instance or grant '%s' does not exist "
                    "for account %s.",
                    access_grant_id,
                    account_id,
                )
            raise
    # snippet-end:[python.example_code.s3-control.DeleteAccessGrant]

    # snippet-start:[python.example_code.s3-control.DeleteAccessGrantsLocation]
    def delete_access_grants_location(
        self, account_id: str, access_grants_location_id: str
    ) -> None:
        """
        Deregisters a location from the Access Grants instance.

        :param account_id: The 12-digit AWS account ID.
        :param access_grants_location_id: The location ID to deregister.
        :raises ClientError: If the API call fails (e.g.,
                 AccessGrantsLocationNotEmptyError).
        """
        try:
            self.s3_control_client.delete_access_grants_location(
                AccountId=account_id,
                AccessGrantsLocationId=access_grants_location_id,
            )
            logger.info(
                "Deleted Access Grants location: %s",
                access_grants_location_id,
            )
        except ClientError as error:
            if (
                error.response["Error"]["Code"]
                == "AccessGrantsLocationNotEmptyError"
            ):
                logger.error(
                    "The location '%s' still has associated grants. "
                    "Delete all grants first.",
                    access_grants_location_id,
                )
            raise
    # snippet-end:[python.example_code.s3-control.DeleteAccessGrantsLocation]

    # snippet-start:[python.example_code.s3-control.DeleteAccessGrantsInstance]
    def delete_access_grants_instance(self, account_id: str) -> None:
        """
        Deletes the S3 Access Grants instance for the specified account.

        :param account_id: The 12-digit AWS account ID.
        :raises ClientError: If the API call fails (e.g.,
                 AccessGrantsInstanceNotEmptyError).
        """
        try:
            self.s3_control_client.delete_access_grants_instance(
                AccountId=account_id
            )
            logger.info(
                "Deleted Access Grants instance for account %s.",
                account_id,
            )
        except ClientError as error:
            if (
                error.response["Error"]["Code"]
                == "AccessGrantsInstanceNotEmptyError"
            ):
                logger.error(
                    "The Access Grants instance for account %s still has "
                    "registered locations. Delete all locations first.",
                    account_id,
                )
            raise
    # snippet-end:[python.example_code.s3-control.DeleteAccessGrantsInstance]
