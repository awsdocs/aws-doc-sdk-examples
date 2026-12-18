# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

"""
Unit tests for the ConnectWrapper class using botocore.stub.Stubber.

Each wrapper method has a success test and an error test that uses
add_client_error to verify the specific exception handling.
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import json
import pytest
import boto3
from botocore.stub import Stubber
from botocore.exceptions import ClientError

from connect_wrapper import ConnectWrapper

# ---------------------------------------------------------------------------
# Constraint-valid fixture constants
# ---------------------------------------------------------------------------
INSTANCE_ID = "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee"
INSTANCE_ARN = (
    "arn:aws:connect:us-east-1:123456789012:instance/aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee"
)
INSTANCE_ALIAS = "sdk-example-20241215-143000"
HOURS_OF_OPERATION_ID = "hhhhhhhh-hhhh-hhhh-hhhh-hhhhhhhhhhhh"
HOURS_OF_OPERATION_ARN = (
    "arn:aws:connect:us-east-1:123456789012:instance/"
    "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee/operating-hours/hhhhhhhh-hhhh-hhhh-hhhh-hhhhhhhhhhhh"
)
QUEUE_ID = "qqqqqqqq-qqqq-qqqq-qqqq-qqqqqqqqqqqq"
QUEUE_ARN = (
    "arn:aws:connect:us-east-1:123456789012:instance/"
    "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee/queue/qqqqqqqq-qqqq-qqqq-qqqq-qqqqqqqqqqqq"
)
CONTACT_FLOW_ID = "ffffffff-ffff-ffff-ffff-ffffffffffff"
CONTACT_FLOW_ARN = (
    "arn:aws:connect:us-east-1:123456789012:instance/"
    "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee/contact-flow/ffffffff-ffff-ffff-ffff-ffffffffffff"
)
ROUTING_PROFILE_ID = "rrrrrrrr-rrrr-rrrr-rrrr-rrrrrrrrrrrr"
ROUTING_PROFILE_ARN = (
    "arn:aws:connect:us-east-1:123456789012:instance/"
    "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee/routing-profile/rrrrrrrr-rrrr-rrrr-rrrr-rrrrrrrrrrrr"
)
SECURITY_PROFILE_ID = "agagagag-agag-agag-agag-agagagagagag"
SECURITY_PROFILE_ARN = (
    "arn:aws:connect:us-east-1:123456789012:instance/"
    "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee/security-profile/agagagag-agag-agag-agag-agagagagagag"
)
USER_ID = "uuuuuuuu-uuuu-uuuu-uuuu-uuuuuuuuuuuu"
USER_ARN = (
    "arn:aws:connect:us-east-1:123456789012:instance/"
    "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee/agent/uuuuuuuu-uuuu-uuuu-uuuu-uuuuuuuuuuuu"
)


@pytest.fixture
def connect_wrapper():
    """Creates a ConnectWrapper with a stubbed client."""
    client = boto3.client("connect", region_name="us-east-1")
    wrapper = ConnectWrapper(client)
    return wrapper


@pytest.fixture
def connect_stubber(connect_wrapper):
    """Returns a Stubber for the wrapper's client."""
    stubber = Stubber(connect_wrapper.connect_client)
    stubber.activate()
    yield stubber
    stubber.assert_no_pending_responses()
    stubber.deactivate()


# ===== CreateInstance =====
class TestCreateInstance:
    def test_create_instance_success(self, connect_wrapper, connect_stubber):
        connect_stubber.add_response(
            "create_instance",
            {"Id": INSTANCE_ID, "Arn": INSTANCE_ARN},
            {
                "IdentityManagementType": "CONNECT_MANAGED",
                "InstanceAlias": INSTANCE_ALIAS,
                "InboundCallsEnabled": True,
                "OutboundCallsEnabled": True,
            },
        )
        result = connect_wrapper.create_instance(instance_alias=INSTANCE_ALIAS)
        assert result["Id"] == INSTANCE_ID
        assert result["Arn"] == INSTANCE_ARN

    def test_create_instance_error(self, connect_wrapper, connect_stubber):
        connect_stubber.add_client_error(
            "create_instance",
            service_error_code="InvalidRequestException",
            service_message="Duplicate instance alias",
        )
        with pytest.raises(ClientError) as exc_info:
            connect_wrapper.create_instance(instance_alias=INSTANCE_ALIAS)
        assert (
            exc_info.value.response["Error"]["Code"] == "InvalidRequestException"
        )


# ===== DescribeInstance =====
class TestDescribeInstance:
    def test_describe_instance_success(self, connect_wrapper, connect_stubber):
        connect_stubber.add_response(
            "describe_instance",
            {
                "Instance": {
                    "Id": INSTANCE_ID,
                    "Arn": INSTANCE_ARN,
                    "InstanceStatus": "ACTIVE",
                    "InstanceAlias": INSTANCE_ALIAS,
                    "IdentityManagementType": "CONNECT_MANAGED",
                    "InboundCallsEnabled": True,
                    "OutboundCallsEnabled": True,
                    "CreatedTime": 1734273000.0,
                }
            },
            {"InstanceId": INSTANCE_ID},
        )
        result = connect_wrapper.describe_instance(INSTANCE_ID)
        assert result["InstanceStatus"] == "ACTIVE"
        assert result["Id"] == INSTANCE_ID

    def test_describe_instance_error(self, connect_wrapper, connect_stubber):
        connect_stubber.add_client_error(
            "describe_instance",
            service_error_code="ResourceNotFoundException",
            service_message="Instance not found",
        )
        with pytest.raises(ClientError) as exc_info:
            connect_wrapper.describe_instance(INSTANCE_ID)
        assert (
            exc_info.value.response["Error"]["Code"] == "ResourceNotFoundException"
        )


# ===== CreateHoursOfOperation =====
class TestCreateHoursOfOperation:
    def test_create_hours_of_operation_success(self, connect_wrapper, connect_stubber):
        config = [
            {
                "Day": "MONDAY",
                "StartTime": {"Hours": 9, "Minutes": 0},
                "EndTime": {"Hours": 17, "Minutes": 0},
            }
        ]
        connect_stubber.add_response(
            "create_hours_of_operation",
            {
                "HoursOfOperationId": HOURS_OF_OPERATION_ID,
                "HoursOfOperationArn": HOURS_OF_OPERATION_ARN,
            },
            {
                "InstanceId": INSTANCE_ID,
                "Name": "Example Hours",
                "Description": "Hours of operation created by SDK example",
                "TimeZone": "America/New_York",
                "Config": config,
            },
        )
        result = connect_wrapper.create_hours_of_operation(
            instance_id=INSTANCE_ID,
            name="Example Hours",
            description="Hours of operation created by SDK example",
            time_zone="America/New_York",
            config=config,
        )
        assert result["HoursOfOperationId"] == HOURS_OF_OPERATION_ID

    def test_create_hours_of_operation_error(self, connect_wrapper, connect_stubber):
        connect_stubber.add_client_error(
            "create_hours_of_operation",
            service_error_code="DuplicateResourceException",
            service_message="Resource already exists",
        )
        with pytest.raises(ClientError) as exc_info:
            connect_wrapper.create_hours_of_operation(
                instance_id=INSTANCE_ID,
                name="Example Hours",
                description="Hours of operation created by SDK example",
                time_zone="America/New_York",
                config=[
                    {
                        "Day": "MONDAY",
                        "StartTime": {"Hours": 9, "Minutes": 0},
                        "EndTime": {"Hours": 17, "Minutes": 0},
                    }
                ],
            )
        assert (
            exc_info.value.response["Error"]["Code"] == "DuplicateResourceException"
        )


# ===== CreateQueue =====
class TestCreateQueue:
    def test_create_queue_success(self, connect_wrapper, connect_stubber):
        connect_stubber.add_response(
            "create_queue",
            {"QueueId": QUEUE_ID, "QueueArn": QUEUE_ARN},
            {
                "InstanceId": INSTANCE_ID,
                "Name": "Example Queue",
                "Description": "Queue created by SDK example",
                "HoursOfOperationId": HOURS_OF_OPERATION_ID,
            },
        )
        result = connect_wrapper.create_queue(
            instance_id=INSTANCE_ID,
            name="Example Queue",
            description="Queue created by SDK example",
            hours_of_operation_id=HOURS_OF_OPERATION_ID,
        )
        assert result["QueueId"] == QUEUE_ID

    def test_create_queue_error(self, connect_wrapper, connect_stubber):
        connect_stubber.add_client_error(
            "create_queue",
            service_error_code="InvalidParameterException",
            service_message="Invalid parameter",
        )
        with pytest.raises(ClientError) as exc_info:
            connect_wrapper.create_queue(
                instance_id=INSTANCE_ID,
                name="Example Queue",
                description="Queue created by SDK example",
                hours_of_operation_id=HOURS_OF_OPERATION_ID,
            )
        assert (
            exc_info.value.response["Error"]["Code"] == "InvalidParameterException"
        )


# ===== CreateContactFlow =====
class TestCreateContactFlow:
    FLOW_CONTENT = json.dumps(
        {
            "Version": "2019-10-30",
            "StartAction": "msg-action-id",
            "Actions": [
                {
                    "Identifier": "msg-action-id",
                    "Type": "MessageParticipant",
                    "Transitions": {
                        "NextAction": "disc-action-id",
                        "Errors": [],
                        "Conditions": [],
                    },
                    "Parameters": {"Text": "Hello from SDK."},
                },
                {
                    "Identifier": "disc-action-id",
                    "Type": "DisconnectParticipant",
                    "Transitions": {},
                    "Parameters": {},
                },
            ],
        }
    )

    def test_create_contact_flow_success(self, connect_wrapper, connect_stubber):
        connect_stubber.add_response(
            "create_contact_flow",
            {
                "ContactFlowId": CONTACT_FLOW_ID,
                "ContactFlowArn": CONTACT_FLOW_ARN,
            },
            {
                "InstanceId": INSTANCE_ID,
                "Name": "Example Contact Flow",
                "Description": "Contact flow created by SDK example",
                "Type": "CONTACT_FLOW",
                "Content": self.FLOW_CONTENT,
                "Status": "PUBLISHED",
            },
        )
        result = connect_wrapper.create_contact_flow(
            instance_id=INSTANCE_ID,
            name="Example Contact Flow",
            description="Contact flow created by SDK example",
            flow_type="CONTACT_FLOW",
            content=self.FLOW_CONTENT,
        )
        assert result["ContactFlowId"] == CONTACT_FLOW_ID

    def test_create_contact_flow_error(self, connect_wrapper, connect_stubber):
        connect_stubber.add_client_error(
            "create_contact_flow",
            service_error_code="InvalidContactFlowException",
            service_message="Contact flow validation failed",
        )
        with pytest.raises(ClientError) as exc_info:
            connect_wrapper.create_contact_flow(
                instance_id=INSTANCE_ID,
                name="Example Contact Flow",
                description="Contact flow created by SDK example",
                flow_type="CONTACT_FLOW",
                content=self.FLOW_CONTENT,
            )
        assert (
            exc_info.value.response["Error"]["Code"]
            == "InvalidContactFlowException"
        )


# ===== CreateRoutingProfile =====
class TestCreateRoutingProfile:
    def test_create_routing_profile_success(self, connect_wrapper, connect_stubber):
        media_concurrencies = [
            {
                "Channel": "VOICE",
                "Concurrency": 1,
                "CrossChannelBehavior": {
                    "BehaviorType": "ROUTE_CURRENT_CHANNEL_ONLY"
                },
            }
        ]
        queue_configs = [
            {
                "QueueReference": {"QueueId": QUEUE_ID, "Channel": "VOICE"},
                "Priority": 1,
                "Delay": 0,
            }
        ]
        connect_stubber.add_response(
            "create_routing_profile",
            {
                "RoutingProfileId": ROUTING_PROFILE_ID,
                "RoutingProfileArn": ROUTING_PROFILE_ARN,
            },
            {
                "InstanceId": INSTANCE_ID,
                "Name": "Example Routing Profile",
                "Description": "Routing profile created by SDK example",
                "DefaultOutboundQueueId": QUEUE_ID,
                "MediaConcurrencies": media_concurrencies,
                "QueueConfigs": queue_configs,
            },
        )
        result = connect_wrapper.create_routing_profile(
            instance_id=INSTANCE_ID,
            name="Example Routing Profile",
            description="Routing profile created by SDK example",
            default_outbound_queue_id=QUEUE_ID,
            media_concurrencies=media_concurrencies,
            queue_configs=queue_configs,
        )
        assert result["RoutingProfileId"] == ROUTING_PROFILE_ID

    def test_create_routing_profile_error(self, connect_wrapper, connect_stubber):
        connect_stubber.add_client_error(
            "create_routing_profile",
            service_error_code="DuplicateResourceException",
            service_message="Resource already exists",
        )
        with pytest.raises(ClientError) as exc_info:
            connect_wrapper.create_routing_profile(
                instance_id=INSTANCE_ID,
                name="Example Routing Profile",
                description="Routing profile created by SDK example",
                default_outbound_queue_id=QUEUE_ID,
                media_concurrencies=[
                    {"Channel": "VOICE", "Concurrency": 1}
                ],
                queue_configs=[
                    {
                        "QueueReference": {
                            "QueueId": QUEUE_ID,
                            "Channel": "VOICE",
                        },
                        "Priority": 1,
                        "Delay": 0,
                    }
                ],
            )
        assert (
            exc_info.value.response["Error"]["Code"] == "DuplicateResourceException"
        )


# ===== ListSecurityProfiles =====
class TestListSecurityProfiles:
    def test_list_security_profiles_success(self, connect_wrapper, connect_stubber):
        connect_stubber.add_response(
            "list_security_profiles",
            {
                "SecurityProfileSummaryList": [
                    {
                        "Id": SECURITY_PROFILE_ID,
                        "Arn": SECURITY_PROFILE_ARN,
                        "Name": "Agent",
                    }
                ]
            },
            {"InstanceId": INSTANCE_ID},
        )
        result = connect_wrapper.list_security_profiles(INSTANCE_ID)
        assert len(result) == 1
        assert result[0]["Name"] == "Agent"

    def test_list_security_profiles_error(self, connect_wrapper, connect_stubber):
        connect_stubber.add_client_error(
            "list_security_profiles",
            service_error_code="ResourceNotFoundException",
            service_message="Instance not found",
        )
        with pytest.raises(ClientError) as exc_info:
            connect_wrapper.list_security_profiles(INSTANCE_ID)
        assert (
            exc_info.value.response["Error"]["Code"] == "ResourceNotFoundException"
        )


# ===== CreateUser =====
class TestCreateUser:
    def test_create_user_success(self, connect_wrapper, connect_stubber):
        connect_stubber.add_response(
            "create_user",
            {"UserId": USER_ID, "UserArn": USER_ARN},
            {
                "InstanceId": INSTANCE_ID,
                "Username": "example-agent",
                "Password": "ExAmPlE!1234",
                "IdentityInfo": {"FirstName": "Example", "LastName": "Agent"},
                "PhoneConfig": {
                    "PhoneType": "SOFT_PHONE",
                    "AutoAccept": False,
                    "AfterContactWorkTimeLimit": 10,
                },
                "SecurityProfileIds": [SECURITY_PROFILE_ID],
                "RoutingProfileId": ROUTING_PROFILE_ID,
            },
        )
        result = connect_wrapper.create_user(
            instance_id=INSTANCE_ID,
            username="example-agent",
            password="ExAmPlE!1234",
            identity_info={"FirstName": "Example", "LastName": "Agent"},
            phone_config={
                "PhoneType": "SOFT_PHONE",
                "AutoAccept": False,
                "AfterContactWorkTimeLimit": 10,
            },
            security_profile_ids=[SECURITY_PROFILE_ID],
            routing_profile_id=ROUTING_PROFILE_ID,
        )
        assert result["UserId"] == USER_ID
        assert result["UserArn"] == USER_ARN

    def test_create_user_error(self, connect_wrapper, connect_stubber):
        connect_stubber.add_client_error(
            "create_user",
            service_error_code="LimitExceededException",
            service_message="Limit exceeded",
        )
        with pytest.raises(ClientError) as exc_info:
            connect_wrapper.create_user(
                instance_id=INSTANCE_ID,
                username="example-agent",
                password="ExAmPlE!1234",
                identity_info={"FirstName": "Example", "LastName": "Agent"},
                phone_config={
                    "PhoneType": "SOFT_PHONE",
                    "AutoAccept": False,
                    "AfterContactWorkTimeLimit": 10,
                },
                security_profile_ids=[SECURITY_PROFILE_ID],
                routing_profile_id=ROUTING_PROFILE_ID,
            )
        assert (
            exc_info.value.response["Error"]["Code"] == "LimitExceededException"
        )


# ===== DeleteUser =====
class TestDeleteUser:
    def test_delete_user_success(self, connect_wrapper, connect_stubber):
        connect_stubber.add_response(
            "delete_user",
            {},
            {"InstanceId": INSTANCE_ID, "UserId": USER_ID},
        )
        connect_wrapper.delete_user(INSTANCE_ID, USER_ID)

    def test_delete_user_error(self, connect_wrapper, connect_stubber):
        connect_stubber.add_client_error(
            "delete_user",
            service_error_code="ResourceNotFoundException",
            service_message="User not found",
        )
        with pytest.raises(ClientError) as exc_info:
            connect_wrapper.delete_user(INSTANCE_ID, USER_ID)
        assert (
            exc_info.value.response["Error"]["Code"] == "ResourceNotFoundException"
        )


# ===== DeleteInstance =====
class TestDeleteInstance:
    def test_delete_instance_success(self, connect_wrapper, connect_stubber):
        connect_stubber.add_response(
            "delete_instance",
            {},
            {"InstanceId": INSTANCE_ID},
        )
        connect_wrapper.delete_instance(INSTANCE_ID)

    def test_delete_instance_error(self, connect_wrapper, connect_stubber):
        connect_stubber.add_client_error(
            "delete_instance",
            service_error_code="ResourceNotFoundException",
            service_message="Instance not found",
        )
        with pytest.raises(ClientError) as exc_info:
            connect_wrapper.delete_instance(INSTANCE_ID)
        assert (
            exc_info.value.response["Error"]["Code"] == "ResourceNotFoundException"
        )
