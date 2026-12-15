# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

"""
Unit tests for the Cases on Contact scenario. The wrapper is mocked, so no AWS
calls are made.
"""

from unittest.mock import MagicMock, patch

import pytest
from botocore.exceptions import ClientError

from cases_on_contact_scenario import MAX_CONTACTS_TO_CHECK, CasesOnContactScenario

INSTANCE_ID = "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee"
ACTIVE_INSTANCE = {
    "Id": INSTANCE_ID,
    "InstanceAlias": "my-instance",
    "InstanceStatus": "ACTIVE",
}
CASES = [{"CaseId": "case-1", "CaseReferenceNumber": "REF12345"}]


def client_error(code):
    return ClientError({"Error": {"Code": code, "Message": "boom"}}, "DescribeContact")


@pytest.fixture
def wrapper():
    mock_wrapper = MagicMock()
    mock_wrapper.list_instances.return_value = [ACTIVE_INSTANCE]
    return mock_wrapper


def test_no_active_instances(wrapper, capsys):
    wrapper.list_instances.return_value = [
        {"Id": "x", "InstanceStatus": "CREATION_FAILED"}
    ]
    CasesOnContactScenario(wrapper).run(contact_id="c-1")
    assert "No active Amazon Connect instances" in capsys.readouterr().out
    wrapper.describe_contact.assert_not_called()
    wrapper.search_contacts.assert_not_called()


def test_supplied_contact_with_cases(wrapper, capsys):
    wrapper.describe_contact.return_value = {
        "Channel": "VOICE",
        "InitiationMethod": "INBOUND",
        "Cases": CASES,
    }
    CasesOnContactScenario(wrapper).run(contact_id="c-1")
    out = capsys.readouterr().out
    assert "case-1" in out
    assert "REF12345" in out
    wrapper.describe_contact.assert_called_once_with(
        instance_id=INSTANCE_ID, contact_id="c-1"
    )
    wrapper.search_contacts.assert_not_called()


def test_supplied_contact_without_cases(wrapper, capsys):
    wrapper.describe_contact.return_value = {"Channel": "CHAT"}
    CasesOnContactScenario(wrapper).run(contact_id="c-1")
    assert "No cases are associated" in capsys.readouterr().out


def test_supplied_contact_not_found(wrapper, capsys):
    wrapper.describe_contact.side_effect = client_error("ResourceNotFoundException")
    CasesOnContactScenario(wrapper).run(contact_id="c-1")
    assert "Couldn't describe that contact" in capsys.readouterr().out


def test_prompt_blank_triggers_search(wrapper):
    wrapper.search_contacts.return_value = []
    with patch("builtins.input", return_value=""):
        CasesOnContactScenario(wrapper).run()
    wrapper.search_contacts.assert_called_once()
    assert wrapper.search_contacts.call_args.kwargs["max_items"] == (
        MAX_CONTACTS_TO_CHECK
    )


def test_prompt_contact_id_skips_search(wrapper):
    wrapper.describe_contact.return_value = {"Cases": CASES}
    with patch("builtins.input", return_value="c-9"):
        CasesOnContactScenario(wrapper).run()
    wrapper.search_contacts.assert_not_called()
    wrapper.describe_contact.assert_called_once_with(
        instance_id=INSTANCE_ID, contact_id="c-9"
    )


def test_search_no_contacts(wrapper, capsys):
    wrapper.search_contacts.return_value = []
    with patch("builtins.input", return_value=""):
        CasesOnContactScenario(wrapper).run()
    assert "No contacts found" in capsys.readouterr().out
    wrapper.describe_contact.assert_not_called()


def test_search_stops_at_first_contact_with_cases(wrapper, capsys):
    wrapper.search_contacts.return_value = [{"Id": "c-1"}, {"Id": "c-2"}, {"Id": "c-3"}]
    wrapper.describe_contact.side_effect = [{}, {"Cases": CASES}, {"Cases": CASES}]
    with patch("builtins.input", return_value=""):
        CasesOnContactScenario(wrapper).run()
    assert wrapper.describe_contact.call_count == 2
    assert "case-1" in capsys.readouterr().out


def test_search_skips_contact_that_fails_to_describe(wrapper, capsys):
    wrapper.search_contacts.return_value = [{"Id": "c-1"}, {"Id": "c-2"}]
    wrapper.describe_contact.side_effect = [
        client_error("ThrottlingException"),
        {"Cases": CASES},
    ]
    with patch("builtins.input", return_value=""):
        CasesOnContactScenario(wrapper).run()
    out = capsys.readouterr().out
    assert "Skipping it" in out
    assert "REF12345" in out


def test_search_none_have_cases(wrapper, capsys):
    wrapper.search_contacts.return_value = [{"Id": "c-1"}, {"Id": "c-2"}]
    wrapper.describe_contact.return_value = {}
    with patch("builtins.input", return_value=""):
        CasesOnContactScenario(wrapper).run()
    assert "none have associated cases" in capsys.readouterr().out
