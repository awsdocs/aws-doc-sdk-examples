# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

"""
Unit tests for the Cases on Contact scenario.
"""

import boto3
import pytest
from botocore.stub import ANY

from cases_on_contact_scenario import MAX_CONTACTS_TO_CHECK, CasesOnContactScenario
from connect_wrapper import ConnectWrapper

INSTANCE_ID = "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee"
ACTIVE_INSTANCE = {
    "Id": INSTANCE_ID,
    "InstanceAlias": "my-instance",
    "InstanceStatus": "ACTIVE",
}
CASES = [{"CaseId": "case-1", "CaseReferenceNumber": "REF12345"}]


class ScenarioManager:
    """Builds a scenario that runs against a stubbed Amazon Connect client."""

    def __init__(self, make_stubber):
        client = boto3.client("connect", region_name="us-east-1")
        self.stubber = make_stubber(client)
        self.scenario = CasesOnContactScenario(ConnectWrapper(client))

    def stub_instance(self):
        self.stubber.stub_list_instances([ACTIVE_INSTANCE])

    def stub_search(self, contact_ids):
        self.stubber.stub_search_contacts(
            INSTANCE_ID,
            ANY,
            ANY,
            [{"Id": contact_id} for contact_id in contact_ids],
            max_results=MAX_CONTACTS_TO_CHECK,
        )

    def stub_describe(self, contact_id, contact=None, error_code=None):
        self.stubber.stub_describe_contact(
            INSTANCE_ID, contact_id, contact, error_code=error_code
        )


@pytest.fixture(name="manager")
def fixture_manager(make_stubber):
    return ScenarioManager(make_stubber)


def test_no_active_instances(manager, capsys):
    manager.stubber.stub_list_instances(
        [{"Id": "x", "InstanceStatus": "CREATION_FAILED"}]
    )

    manager.scenario.run(contact_id="c-1")

    assert "No active Amazon Connect instances" in capsys.readouterr().out


def test_supplied_contact_with_cases(manager, capsys):
    manager.stub_instance()
    manager.stub_describe(
        "c-1",
        {
            "Id": "c-1",
            "Channel": "VOICE",
            "InitiationMethod": "INBOUND",
            "Cases": CASES,
        },
    )

    manager.scenario.run(contact_id="c-1")

    out = capsys.readouterr().out
    assert "case-1" in out
    assert "REF12345" in out


def test_supplied_contact_without_cases(manager, capsys):
    manager.stub_instance()
    manager.stub_describe("c-1", {"Id": "c-1", "Channel": "CHAT"})

    manager.scenario.run(contact_id="c-1")

    assert "No cases are associated" in capsys.readouterr().out


def test_supplied_contact_not_found(manager, capsys):
    manager.stub_instance()
    manager.stub_describe("c-1", error_code="ResourceNotFoundException")

    manager.scenario.run(contact_id="c-1")

    assert "Couldn't describe that contact" in capsys.readouterr().out


def test_prompt_contact_id_skips_search(manager, input_mocker, capsys):
    input_mocker.mock_answers(["c-9"])
    manager.stub_instance()
    manager.stub_describe("c-9", {"Id": "c-9", "Cases": CASES})

    manager.scenario.run()

    assert "REF12345" in capsys.readouterr().out


def test_search_no_contacts(manager, input_mocker, capsys):
    input_mocker.mock_answers([""])
    manager.stub_instance()
    manager.stub_search([])

    manager.scenario.run()

    assert "No contacts found" in capsys.readouterr().out


def test_search_stops_at_first_contact_with_cases(manager, input_mocker, capsys):
    input_mocker.mock_answers([""])
    manager.stub_instance()
    manager.stub_search(["c-1", "c-2", "c-3"])
    manager.stub_describe("c-1")
    manager.stub_describe("c-2", {"Id": "c-2", "Cases": CASES})
    # c-3 is not stubbed. Describing it would fail the test.

    manager.scenario.run()

    assert "case-1" in capsys.readouterr().out


def test_search_skips_contact_that_fails_to_describe(manager, input_mocker, capsys):
    input_mocker.mock_answers([""])
    manager.stub_instance()
    manager.stub_search(["c-1", "c-2"])
    manager.stub_describe("c-1", error_code="ThrottlingException")
    manager.stub_describe("c-2", {"Id": "c-2", "Cases": CASES})

    manager.scenario.run()

    out = capsys.readouterr().out
    assert "Skipping it" in out
    assert "REF12345" in out


def test_search_none_have_cases(manager, input_mocker, capsys):
    input_mocker.mock_answers([""])
    manager.stub_instance()
    manager.stub_search(["c-1", "c-2"])
    manager.stub_describe("c-1")
    manager.stub_describe("c-2")

    manager.scenario.run()

    assert "none have associated cases" in capsys.readouterr().out
