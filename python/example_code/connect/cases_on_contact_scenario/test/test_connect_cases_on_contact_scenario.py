# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

"""
Unit tests for the Cases on Contact scenario.
"""

import re

import boto3
import pytest
from botocore.stub import ANY

from cases_on_contact_scenario import (
    MAX_CONTACTS_TO_CHECK,
    CasesOnContactScenario,
    main,
)
from cases_on_contact_wrapper import ConnectWrapper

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
        self.wrapper = ConnectWrapper(client)
        self.scenario = CasesOnContactScenario(self.wrapper)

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


@pytest.mark.parametrize("contact_count", [1, 2, 3])
def test_search_all_lookups_denied_is_failure(
    manager, input_mocker, capsys, contact_count
):
    """Requirements 2.1 and 2.2: denied lookups are not reported as no cases."""
    input_mocker.mock_answers([""])
    manager.stub_instance()
    contact_ids = [f"c-{i}" for i in range(contact_count)]
    manager.stub_search(contact_ids)
    for contact_id in contact_ids:
        manager.stub_describe(contact_id, error_code="AccessDeniedException")

    result = manager.scenario.run()

    out = capsys.readouterr().out
    assert "none have associated cases" not in out
    assert re.search(rf"\b{contact_count}\b[^\n]*(could not be read|unread)", out)
    assert result is False


@pytest.mark.parametrize("read_count", [1, 2])
def test_search_partial_failure_counts_read_and_unread(
    manager, input_mocker, capsys, read_count
):
    """Requirement 2.3: read and unread contacts are counted separately."""
    input_mocker.mock_answers([""])
    manager.stub_instance()
    contact_ids = [f"c-{i}" for i in range(read_count + 1)]
    manager.stub_search(contact_ids)
    manager.stub_describe(contact_ids[0], error_code="ThrottlingException")
    for contact_id in contact_ids[1:]:
        manager.stub_describe(contact_id)

    result = manager.scenario.run()

    out = capsys.readouterr().out
    assert f"Read {read_count} contact(s)" in out
    assert "1 contact(s) could not be read" in out
    assert result is True


def test_direct_access_denied_is_reported_as_denied(manager, capsys):
    """Requirement 2.4: access denial is not blamed on the ContactId or its age."""
    manager.stub_instance()
    manager.stub_describe("c-1", error_code="AccessDeniedException")
    result = manager.scenario.run(contact_id="c-1")
    out = capsys.readouterr().out
    assert re.search(r"access[^\n]*denied|denied[^\n]*access", out, re.IGNORECASE)
    assert "24 months" not in out
    assert result is False


@pytest.mark.parametrize(
    "error_code", ["ResourceNotFoundException", "ThrottlingException"]
)
def test_direct_other_client_error_is_failure(manager, capsys, error_code):
    """Requirement 2.5: any unreadable supplied contact is a failure result."""
    manager.stub_instance()
    manager.stub_describe("c-1", error_code=error_code)
    result = manager.scenario.run(contact_id="c-1")
    assert "Couldn't describe that contact" in capsys.readouterr().out
    assert result is False


def test_main_exits_nonzero_when_contact_cannot_be_read(
    manager, input_mocker, monkeypatch
):
    """Requirements 2.2 and 2.5: a failed run exits with code 1."""
    monkeypatch.setattr(ConnectWrapper, "from_client", lambda: manager.wrapper)
    input_mocker.mock_answers(["c-1"])
    manager.stub_instance()
    manager.stub_describe("c-1", error_code="AccessDeniedException")
    with pytest.raises(SystemExit) as exc_info:
        main()
    assert exc_info.value.code == 1


def test_main_exits_zero_when_contact_is_read(manager, input_mocker, monkeypatch):
    """Requirements 2.2 and 2.5: a successful run exits with code 0."""
    monkeypatch.setattr(ConnectWrapper, "from_client", lambda: manager.wrapper)
    input_mocker.mock_answers(["c-1"])
    manager.stub_instance()
    manager.stub_describe("c-1", {"Id": "c-1", "Cases": CASES})
    with pytest.raises(SystemExit) as exc_info:
        main()
    assert exc_info.value.code == 0


# ----- Preservation: output for runs unaffected by the denied-lookup fix -----
# These pin key output strings and pass both before and after the fix.
# Requirements 3.1-3.7. "result is not False" holds for None (unfixed) and True.


def test_preserve_search_contact_with_cases(manager, input_mocker, capsys):
    """Requirement 3.1."""
    input_mocker.mock_answers([""])
    manager.stub_instance()
    manager.stub_search(["c-1"])
    manager.stub_describe("c-1", {"Id": "c-1", "Cases": CASES})

    result = manager.scenario.run()

    out = capsys.readouterr().out
    assert "Checking contact 1: c-1" in out
    assert "Contact c-1 has 1 associated case(s)!" in out
    assert "Case ID:              case-1" in out
    assert "Case Reference Number: REF12345" in out
    assert "none have associated cases" not in out
    assert "Scenario complete" in out
    assert result is not False


def test_preserve_search_skipped_contact_then_contact_with_cases(
    manager, input_mocker, capsys
):
    """Requirement 3.2."""
    input_mocker.mock_answers([""])
    manager.stub_instance()
    manager.stub_search(["c-1", "c-2"])
    manager.stub_describe("c-1", error_code="ThrottlingException")
    manager.stub_describe("c-2", {"Id": "c-2", "Cases": CASES})

    result = manager.scenario.run()

    out = capsys.readouterr().out
    assert "Checking contact 1: c-1" in out
    assert "Couldn't describe this contact. Skipping it." in out
    assert "Checking contact 2: c-2" in out
    assert "Contact c-2 has 1 associated case(s)!" in out
    assert "none have associated cases" not in out
    assert result is not False


def test_preserve_search_all_read_without_cases(manager, input_mocker, capsys):
    """Requirement 3.3. The count wording changes in the fix, so it isn't pinned."""
    input_mocker.mock_answers([""])
    manager.stub_instance()
    manager.stub_search(["c-1", "c-2"])
    manager.stub_describe("c-1")
    manager.stub_describe("c-2")

    result = manager.scenario.run()

    out = capsys.readouterr().out
    assert "Checking contact 2: c-2" in out
    assert "none have associated cases" in out
    assert (
        "Try supplying a ContactId of a contact that is linked to a case." in out
    )
    assert "Scenario complete" in out
    assert result is not False


def test_preserve_search_no_contacts(manager, input_mocker, capsys):
    """Requirement 3.4."""
    input_mocker.mock_answers([""])
    manager.stub_instance()
    manager.stub_search([])

    result = manager.scenario.run()

    out = capsys.readouterr().out
    assert "No contacts found in the last 7 days." in out
    assert "supply a ContactId directly" in out
    assert "none have associated cases" not in out
    assert "Scenario complete" in out
    assert result is not False


def test_preserve_no_active_instance(manager, capsys):
    """Requirement 3.5."""
    manager.stubber.stub_list_instances(
        [{"Id": "x", "InstanceStatus": "CREATION_FAILED"}]
    )

    result = manager.scenario.run(contact_id="c-1")

    out = capsys.readouterr().out
    assert "No active Amazon Connect instances found." in out
    assert "Scenario complete" not in out
    assert result is not False


def test_preserve_direct_with_cases(manager, capsys):
    """Requirement 3.6."""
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

    result = manager.scenario.run(contact_id="c-1")

    out = capsys.readouterr().out
    assert "Describing contact c-1" in out
    assert "Channel: VOICE" in out
    assert "Initiation method: INBOUND" in out
    assert "This contact has 1 associated case(s)." in out
    assert "Case ID:              case-1" in out
    assert "Case Reference Number: REF12345" in out
    assert "Scenario complete" in out
    assert result is not False


def test_preserve_direct_without_cases(manager, capsys):
    """Requirement 3.6."""
    manager.stub_instance()
    manager.stub_describe("c-1", {"Id": "c-1", "Channel": "CHAT"})

    result = manager.scenario.run(contact_id="c-1")

    out = capsys.readouterr().out
    assert "Channel: CHAT" in out
    assert "No cases are associated with this contact." in out
    assert "Scenario complete" in out
    assert result is not False


def test_preserve_direct_not_found_hint(manager, capsys):
    """Requirement 3.7. The result becomes False after the fix, so it isn't pinned."""
    manager.stub_instance()
    manager.stub_describe("c-1", error_code="ResourceNotFoundException")

    manager.scenario.run(contact_id="c-1")

    out = capsys.readouterr().out
    assert "Couldn't describe that contact." in out
    assert (
        "Check that the ContactId belongs to this instance and is less than 24 "
        "months old." in out
    )


OTHER_INSTANCE_ID = "11111111-2222-3333-4444-555555555555"
OTHER_INSTANCE = {
    "Id": OTHER_INSTANCE_ID,
    "InstanceAlias": "other-instance",
    "InstanceStatus": "ACTIVE",
}


@pytest.mark.parametrize("answer", ["1", "2"])
def test_multiple_active_instances_user_chooses(
    manager, input_mocker, capsys, answer
):
    chosen = [ACTIVE_INSTANCE, OTHER_INSTANCE][int(answer) - 1]
    manager.stubber.stub_list_instances([ACTIVE_INSTANCE, OTHER_INSTANCE])
    input_mocker.mock_answers([answer, "c-1"])
    manager.stubber.stub_describe_contact(
        chosen["Id"], "c-1", {"Id": "c-1", "Channel": "CHAT", "Cases": CASES}
    )

    result = manager.scenario.run()

    out = capsys.readouterr().out
    assert result is not False
    assert "2 active instances" in out
    assert f"Using instance: {chosen['InstanceAlias']}" in out
    assert "REF12345" in out


def test_single_active_instance_is_not_prompted(manager, capsys):
    manager.stubber.stub_list_instances(
        [ACTIVE_INSTANCE, {"Id": "x", "InstanceStatus": "CREATION_FAILED"}]
    )
    manager.stubber.stub_describe_contact(
        INSTANCE_ID, "c-1", {"Id": "c-1", "Channel": "CHAT"}
    )

    manager.scenario.run(contact_id="c-1")

    out = capsys.readouterr().out
    assert "Using instance: my-instance" in out
    assert "active instances" not in out
