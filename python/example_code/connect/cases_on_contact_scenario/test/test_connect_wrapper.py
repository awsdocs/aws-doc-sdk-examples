# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

"""
Unit tests for the ConnectWrapper class using botocore.stub.Stubber.
Every AWS call is stubbed; no real AWS credentials are needed.
"""

from datetime import datetime, timezone

import boto3
import pytest
from botocore.stub import Stubber

from connect_wrapper import ConnectWrapper

# ---------------------------------------------------------------------------
# Constraint-valid fixture constants
# ---------------------------------------------------------------------------
INSTANCE_ID = "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee"
INSTANCE_ARN = (
    "arn:aws:connect:us-east-1:123456789012:instance/"
    "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee"
)
CONTACT_ID = "11111111-2222-3333-4444-555555555555"
CONTACT_ARN = (
    "arn:aws:connect:us-east-1:123456789012:instance/"
    "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee/contact/"
    "11111111-2222-3333-4444-555555555555"
)
CASE_ID = "cccccccc-dddd-eeee-ffff-aaaaaaaaaaaa"
CASE_REF = "REF12345"
SERVICE_ROLE = (
    "arn:aws:iam::123456789012:role/aws-service-role/"
    "connect.amazonaws.com/AWSServiceRoleForAmazonConnect"
)
CREATED_TIME = datetime(2024, 1, 15, 12, 0, 0, tzinfo=timezone.utc)
INITIATION_TS = datetime(2024, 6, 1, 10, 0, 0, tzinfo=timezone.utc)
DISCONNECT_TS = datetime(2024, 6, 1, 10, 30, 0, tzinfo=timezone.utc)


@pytest.fixture
def connect_wrapper():
    """Creates a ConnectWrapper with a stubbed client."""
    client = boto3.client("connect", region_name="us-east-1")
    wrapper = ConnectWrapper(client)
    return wrapper


# ===================================================================
# ListInstances
# ===================================================================
class TestListInstances:
    """Unit tests for ConnectWrapper.list_instances."""

    def test_list_instances_success(self, connect_wrapper):
        """ListInstances returns a list of instance summaries."""
        stubber = Stubber(connect_wrapper.connect_client)
        stubber.add_response(
            "list_instances",
            {
                "InstanceSummaryList": [
                    {
                        "Id": INSTANCE_ID,
                        "Arn": INSTANCE_ARN,
                        "IdentityManagementType": "CONNECT_MANAGED",
                        "InstanceAlias": "my-instance",
                        "CreatedTime": CREATED_TIME,
                        "ServiceRole": SERVICE_ROLE,
                        "InstanceStatus": "ACTIVE",
                        "InboundCallsEnabled": True,
                        "OutboundCallsEnabled": True,
                    }
                ],
            },
            expected_params={},
        )
        stubber.activate()
        try:
            instances = connect_wrapper.list_instances()
            assert len(instances) == 1
            assert instances[0]["Id"] == INSTANCE_ID
            assert instances[0]["InstanceStatus"] == "ACTIVE"
        finally:
            stubber.deactivate()
            stubber.assert_no_pending_responses()

    def test_list_instances_error(self, connect_wrapper):
        """ListInstances raises InvalidRequestException."""
        stubber = Stubber(connect_wrapper.connect_client)
        stubber.add_client_error(
            "list_instances",
            service_error_code="InvalidRequestException",
            service_message="The request is not valid.",
        )
        stubber.activate()
        try:
            with pytest.raises(Exception) as exc_info:
                connect_wrapper.list_instances()
            assert exc_info.value.response["Error"]["Code"] == "InvalidRequestException"
        finally:
            stubber.deactivate()


# ===================================================================
# DescribeContact
# ===================================================================
class TestDescribeContact:
    """Unit tests for ConnectWrapper.describe_contact."""

    def test_describe_contact_success(self, connect_wrapper):
        """DescribeContact returns contact details including Cases."""
        stubber = Stubber(connect_wrapper.connect_client)
        stubber.add_response(
            "describe_contact",
            {
                "Contact": {
                    "Arn": CONTACT_ARN,
                    "Id": CONTACT_ID,
                    "InitiationMethod": "INBOUND",
                    "Channel": "VOICE",
                    "InitiationTimestamp": INITIATION_TS,
                    "DisconnectTimestamp": DISCONNECT_TS,
                    "LastUpdateTimestamp": DISCONNECT_TS,
                }
            },
            expected_params={
                "InstanceId": INSTANCE_ID,
                "ContactId": CONTACT_ID,
            },
        )
        stubber.activate()
        try:
            contact = connect_wrapper.describe_contact(
                instance_id=INSTANCE_ID, contact_id=CONTACT_ID
            )
            assert contact["Id"] == CONTACT_ID
            assert contact["Channel"] == "VOICE"
        finally:
            stubber.deactivate()
            stubber.assert_no_pending_responses()

    def test_describe_contact_with_cases(self, connect_wrapper):
        """DescribeContact returns the Cases field with case entries."""
        stubber = Stubber(connect_wrapper.connect_client)
        stubber.add_response(
            "describe_contact",
            {
                "Contact": {
                    "Id": CONTACT_ID,
                    "Channel": "VOICE",
                    "Cases": [
                        {"CaseId": CASE_ID, "CaseReferenceNumber": CASE_REF},
                    ],
                }
            },
            expected_params={
                "InstanceId": INSTANCE_ID,
                "ContactId": CONTACT_ID,
            },
        )
        stubber.activate()
        try:
            contact = connect_wrapper.describe_contact(
                instance_id=INSTANCE_ID, contact_id=CONTACT_ID
            )
            assert contact["Cases"] == [
                {"CaseId": CASE_ID, "CaseReferenceNumber": CASE_REF}
            ]
        finally:
            stubber.deactivate()
            stubber.assert_no_pending_responses()

    def test_describe_contact_not_found(self, connect_wrapper):
        """DescribeContact raises ResourceNotFoundException."""
        stubber = Stubber(connect_wrapper.connect_client)
        stubber.add_client_error(
            "describe_contact",
            service_error_code="ResourceNotFoundException",
            service_message="The contact was not found.",
            expected_params={
                "InstanceId": INSTANCE_ID,
                "ContactId": CONTACT_ID,
            },
        )
        stubber.activate()
        try:
            with pytest.raises(Exception) as exc_info:
                connect_wrapper.describe_contact(
                    instance_id=INSTANCE_ID, contact_id=CONTACT_ID
                )
            assert (
                exc_info.value.response["Error"]["Code"] == "ResourceNotFoundException"
            )
        finally:
            stubber.deactivate()

    def test_describe_contact_invalid_parameter(self, connect_wrapper):
        """DescribeContact raises InvalidParameterException."""
        stubber = Stubber(connect_wrapper.connect_client)
        stubber.add_client_error(
            "describe_contact",
            service_error_code="InvalidParameterException",
            service_message="One or more parameters are not valid.",
            expected_params={
                "InstanceId": INSTANCE_ID,
                "ContactId": CONTACT_ID,
            },
        )
        stubber.activate()
        try:
            with pytest.raises(Exception) as exc_info:
                connect_wrapper.describe_contact(
                    instance_id=INSTANCE_ID, contact_id=CONTACT_ID
                )
            assert (
                exc_info.value.response["Error"]["Code"] == "InvalidParameterException"
            )
        finally:
            stubber.deactivate()

    def test_describe_contact_throttling(self, connect_wrapper):
        """DescribeContact raises ThrottlingException."""
        stubber = Stubber(connect_wrapper.connect_client)
        stubber.add_client_error(
            "describe_contact",
            service_error_code="ThrottlingException",
            service_message="Rate exceeded.",
            expected_params={
                "InstanceId": INSTANCE_ID,
                "ContactId": CONTACT_ID,
            },
        )
        stubber.activate()
        try:
            with pytest.raises(Exception) as exc_info:
                connect_wrapper.describe_contact(
                    instance_id=INSTANCE_ID, contact_id=CONTACT_ID
                )
            assert exc_info.value.response["Error"]["Code"] == "ThrottlingException"
        finally:
            stubber.deactivate()


# ===================================================================
# SearchContacts
# ===================================================================
class TestSearchContacts:
    """Unit tests for ConnectWrapper.search_contacts."""

    def test_search_contacts_success(self, connect_wrapper):
        """SearchContacts returns a list of contact summaries."""
        start_time = datetime(2024, 6, 1, 0, 0, 0, tzinfo=timezone.utc)
        end_time = datetime(2024, 6, 7, 23, 59, 59, tzinfo=timezone.utc)
        stubber = Stubber(connect_wrapper.connect_client)
        stubber.add_response(
            "search_contacts",
            {
                "Contacts": [
                    {
                        "Arn": CONTACT_ARN,
                        "Id": CONTACT_ID,
                        "Channel": "VOICE",
                        "InitiationTimestamp": INITIATION_TS,
                        "InitiationMethod": "INBOUND",
                    }
                ],
                "TotalCount": 1,
            },
            expected_params={
                "InstanceId": INSTANCE_ID,
                "TimeRange": {
                    "Type": "INITIATION_TIMESTAMP",
                    "StartTime": start_time,
                    "EndTime": end_time,
                },
                "MaxResults": 100,
            },
        )
        stubber.activate()
        try:
            contacts = connect_wrapper.search_contacts(
                instance_id=INSTANCE_ID,
                start_time=start_time,
                end_time=end_time,
            )
            assert len(contacts) == 1
            assert contacts[0]["Id"] == CONTACT_ID
        finally:
            stubber.deactivate()
            stubber.assert_no_pending_responses()

    def test_search_contacts_stops_at_max_items(self, connect_wrapper):
        """SearchContacts stops paging once max_items contacts are returned."""
        start_time = datetime(2024, 6, 1, 0, 0, 0, tzinfo=timezone.utc)
        end_time = datetime(2024, 6, 7, 23, 59, 59, tzinfo=timezone.utc)
        stubber = Stubber(connect_wrapper.connect_client)
        stubber.add_response(
            "search_contacts",
            {
                "Contacts": [{"Arn": CONTACT_ARN, "Id": CONTACT_ID}],
                "NextToken": "token-1",
            },
            expected_params={
                "InstanceId": INSTANCE_ID,
                "TimeRange": {
                    "Type": "INITIATION_TIMESTAMP",
                    "StartTime": start_time,
                    "EndTime": end_time,
                },
                "MaxResults": 1,
            },
        )
        stubber.activate()
        try:
            contacts = connect_wrapper.search_contacts(
                instance_id=INSTANCE_ID,
                start_time=start_time,
                end_time=end_time,
                max_items=1,
            )
            assert len(contacts) == 1
        finally:
            stubber.deactivate()
            stubber.assert_no_pending_responses()

    def test_search_contacts_invalid_parameter(self, connect_wrapper):
        """SearchContacts raises InvalidParameterException."""
        start_time = datetime(2024, 6, 1, 0, 0, 0, tzinfo=timezone.utc)
        end_time = datetime(2024, 6, 7, 23, 59, 59, tzinfo=timezone.utc)
        stubber = Stubber(connect_wrapper.connect_client)
        stubber.add_client_error(
            "search_contacts",
            service_error_code="InvalidParameterException",
            service_message="One or more parameters are not valid.",
            expected_params={
                "InstanceId": INSTANCE_ID,
                "TimeRange": {
                    "Type": "INITIATION_TIMESTAMP",
                    "StartTime": start_time,
                    "EndTime": end_time,
                },
                "MaxResults": 100,
            },
        )
        stubber.activate()
        try:
            with pytest.raises(Exception) as exc_info:
                connect_wrapper.search_contacts(
                    instance_id=INSTANCE_ID,
                    start_time=start_time,
                    end_time=end_time,
                )
            assert (
                exc_info.value.response["Error"]["Code"] == "InvalidParameterException"
            )
        finally:
            stubber.deactivate()

    def test_search_contacts_resource_not_found(self, connect_wrapper):
        """SearchContacts raises ResourceNotFoundException."""
        start_time = datetime(2024, 6, 1, 0, 0, 0, tzinfo=timezone.utc)
        end_time = datetime(2024, 6, 7, 23, 59, 59, tzinfo=timezone.utc)
        stubber = Stubber(connect_wrapper.connect_client)
        stubber.add_client_error(
            "search_contacts",
            service_error_code="ResourceNotFoundException",
            service_message="Instance not found.",
            expected_params={
                "InstanceId": INSTANCE_ID,
                "TimeRange": {
                    "Type": "INITIATION_TIMESTAMP",
                    "StartTime": start_time,
                    "EndTime": end_time,
                },
                "MaxResults": 100,
            },
        )
        stubber.activate()
        try:
            with pytest.raises(Exception) as exc_info:
                connect_wrapper.search_contacts(
                    instance_id=INSTANCE_ID,
                    start_time=start_time,
                    end_time=end_time,
                )
            assert (
                exc_info.value.response["Error"]["Code"] == "ResourceNotFoundException"
            )
        finally:
            stubber.deactivate()

    def test_search_contacts_throttling(self, connect_wrapper):
        """SearchContacts raises ThrottlingException."""
        start_time = datetime(2024, 6, 1, 0, 0, 0, tzinfo=timezone.utc)
        end_time = datetime(2024, 6, 7, 23, 59, 59, tzinfo=timezone.utc)
        stubber = Stubber(connect_wrapper.connect_client)
        stubber.add_client_error(
            "search_contacts",
            service_error_code="ThrottlingException",
            service_message="Rate exceeded.",
            expected_params={
                "InstanceId": INSTANCE_ID,
                "TimeRange": {
                    "Type": "INITIATION_TIMESTAMP",
                    "StartTime": start_time,
                    "EndTime": end_time,
                },
                "MaxResults": 100,
            },
        )
        stubber.activate()
        try:
            with pytest.raises(Exception) as exc_info:
                connect_wrapper.search_contacts(
                    instance_id=INSTANCE_ID,
                    start_time=start_time,
                    end_time=end_time,
                )
            assert exc_info.value.response["Error"]["Code"] == "ThrottlingException"
        finally:
            stubber.deactivate()
