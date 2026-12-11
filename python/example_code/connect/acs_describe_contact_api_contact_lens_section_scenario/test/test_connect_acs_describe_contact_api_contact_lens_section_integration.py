# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

"""
Integration test for the DescribeContact Contact Lens scenario.

The test runs against a standing CloudFormation stack (see
resources/cfn_template.yaml). Amazon Connect limits how many instances an
account can create or delete in 30 days, so the stack is deployed once and
reused. On each run the test starts a new chat contact on the stack's contact
flow, waits for the Contact Lens configuration to appear on the contact, and
then runs the scenario with user input mocked.

Setup, once per account and Region:

    aws cloudformation deploy \\
        --stack-name ContactLensDescribeContactFixture \\
        --template-file resources/cfn_template.yaml

Optionally set CONNECT_STACK_NAME if you used a different stack name.

Marked with @pytest.mark.integ and skipped when the stack does not exist.
"""

import json
import os
import time
from unittest.mock import patch

import boto3
import pytest
import websocket
from botocore.exceptions import ClientError

from connect_wrapper import ConnectWrapper
from acs_describe_contact_api_contact_lens_section_scenario import run_scenario

DEFAULT_STACK_NAME = "ContactLensDescribeContactFixture"
CHAT_TIMEOUT_SECONDS = 30
CHAT_ENDED_EVENT = "application/vnd.amazonaws.connect.event.chat.ended"
POLL_TIMEOUT_SECONDS = 120
POLL_INTERVAL_SECONDS = 10


def get_stack_outputs(stack_name: str) -> dict:
    """Returns the outputs of the fixture stack, or skips if it is not deployed."""
    cfn = boto3.client("cloudformation")
    try:
        stacks = cfn.describe_stacks(StackName=stack_name)["Stacks"]
    except ClientError as err:
        if err.response["Error"]["Code"] == "ValidationError":
            pytest.skip(
                f"Stack '{stack_name}' not found. Deploy resources/cfn_template.yaml "
                "or set CONNECT_STACK_NAME."
            )
        raise
    outputs = {o["OutputKey"]: o["OutputValue"] for o in stacks[0].get("Outputs", [])}
    if "InstanceId" not in outputs or "ContactFlowId" not in outputs:
        pytest.skip(
            f"Stack '{stack_name}' is missing the InstanceId/ContactFlowId outputs."
        )
    return outputs


def create_chat_contact(instance_id: str, contact_flow_id: str) -> str:
    """
    Starts a chat on the contact flow and waits for the flow to end it.

    Amazon Connect runs a chat's contact flow only after the customer's
    WebSocket connection subscribes to the aws/chat topic, so the test opens
    that connection instead of using the connection token alone.
    """
    connect = boto3.client("connect")
    participant = boto3.client("connectparticipant")

    chat = connect.start_chat_contact(
        InstanceId=instance_id,
        ContactFlowId=contact_flow_id,
        ParticipantDetails={"DisplayName": "integ-test"},
    )
    connection = participant.create_participant_connection(
        Type=["WEBSOCKET", "CONNECTION_CREDENTIALS"],
        ParticipantToken=chat["ParticipantToken"],
    )
    token = connection["ConnectionCredentials"]["ConnectionToken"]

    ws = websocket.create_connection(
        connection["Websocket"]["Url"], timeout=CHAT_TIMEOUT_SECONDS
    )
    chat_ended = False
    try:
        ws.send(
            json.dumps({"topic": "aws/subscribe", "content": {"topics": ["aws/chat"]}})
        )
        participant.send_message(
            ContentType="text/plain",
            Content="Hello, this is a Contact Lens test.",
            ConnectionToken=token,
        )
        # The flow sends a goodbye message and then ends the chat.
        while not chat_ended:
            message = json.loads(ws.recv())
            if message.get("topic") != "aws/chat":
                continue
            body = json.loads(message.get("content", "{}"))
            chat_ended = body.get("ContentType") == CHAT_ENDED_EVENT
    except (
        websocket.WebSocketTimeoutException,
        websocket.WebSocketConnectionClosedException,
    ):
        pass
    finally:
        ws.close()

    if not chat_ended:
        # Don't leave the contact open if the flow didn't end it.
        try:
            participant.disconnect_participant(ConnectionToken=token)
        except ClientError:
            pass
        pytest.fail(
            f"The contact flow did not end chat {chat['ContactId']} within "
            f"{CHAT_TIMEOUT_SECONDS} seconds."
        )
    return chat["ContactId"]


def wait_for_analytics_configuration(
    wrapper: ConnectWrapper, instance_id: str, contact_id: str
) -> dict:
    """Polls DescribeContact until the Contact Lens configuration is present."""
    deadline = time.time() + POLL_TIMEOUT_SECONDS
    while time.time() < deadline:
        contact = wrapper.describe_contact(instance_id, contact_id)
        config = ConnectWrapper.extract_analytics_configuration(contact)
        if config is not None:
            return config
        time.sleep(POLL_INTERVAL_SECONDS)
    pytest.fail(
        f"Contact Lens configuration did not appear on contact {contact_id} "
        f"within {POLL_TIMEOUT_SECONDS} seconds."
    )


@pytest.mark.integ
def test_scenario_integration(capsys):
    """
    Run the full DescribeContact Contact Lens scenario against real AWS.

    The fixture stack is long lived, so nothing is cleaned up. Each run adds
    one short chat contact.
    """
    outputs = get_stack_outputs(
        os.environ.get("CONNECT_STACK_NAME", DEFAULT_STACK_NAME)
    )
    instance_id = outputs["InstanceId"]

    wrapper = ConnectWrapper(boto3.client("connect"))
    contact_id = create_chat_contact(instance_id, outputs["ContactFlowId"])
    config = wait_for_analytics_configuration(wrapper, instance_id, contact_id)
    assert ConnectWrapper.is_analytics_enabled(config)

    # The scenario only asks which instance to use when there is more than one
    # active instance, in the same order that list_instances returns them.
    active = [
        i for i in wrapper.list_instances() if i.get("InstanceStatus") == "ACTIVE"
    ]
    answers = [contact_id]
    if len(active) > 1:
        position = [i["Id"] for i in active].index(instance_id) + 1
        answers.insert(0, str(position))
    mock_inputs = iter(answers)

    with patch("builtins.input", lambda prompt="": next(mock_inputs)):
        run_scenario(wrapper)

    output = capsys.readouterr().out
    assert "Scenario complete!" in output
    assert "Analytics Enabled  : True" in output
    assert "Language Locale    : en-US" in output
    # Unset settings are shown as N/A, not as Python's None.
    assert ": None\n" not in output
