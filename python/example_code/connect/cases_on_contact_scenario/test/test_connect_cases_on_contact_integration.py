# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

"""
Integration test for the Cases on Contact scenario.

Marked with @pytest.mark.integ and only runs against real AWS. User input is
mocked so the test runs without human interaction.
"""

import pytest

from cases_on_contact_scenario import CasesOnContactScenario
from cases_on_contact_wrapper import ConnectWrapper


@pytest.mark.integ
def test_cases_on_contact_scenario_integration(input_mocker):
    """
    Runs the full Cases on Contact scenario against a real AWS account.
    No ContactId is supplied, which forces a search. All operations are
    read-only, so no cleanup is needed. When the account has several active
    instances, the scenario asks which one to use, so the test picks the first.
    """
    wrapper = ConnectWrapper.from_client()
    active_instances = [
        inst
        for inst in wrapper.list_instances()
        if inst.get("InstanceStatus") == "ACTIVE"
    ]
    answers = ["1", ""] if len(active_instances) > 1 else [""]
    input_mocker.mock_answers(answers)

    # run() returns False when no contact could be read, for example when the
    # account lacks connect:DescribeContact. Finding zero cases still passes.
    assert CasesOnContactScenario(wrapper).run()
