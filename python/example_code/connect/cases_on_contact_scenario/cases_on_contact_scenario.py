# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

"""
Amazon Connect — Cases on Contact Scenario

This scenario demonstrates the Cases on Contact feature in Amazon Connect.
It shows how to retrieve contacts and inspect the Cases field, which contains
case IDs and reference numbers linked to a contact. This eliminates the need
for separate lookups to the Cases service when agents or applications need to
see which cases are associated with a given contact interaction.

The scenario performs the following steps:

1. Setup — Identify an active Amazon Connect instance.
2. Find a contact — Use a user-supplied ContactId or search for recent contacts.
3. Describe a contact — Use DescribeContact to retrieve details including the
   Cases field.
4. Display case information — Show each CaseId and CaseReferenceNumber.
5. Cleanup — No cleanup required (read-only operations).
"""

import logging
import os
import sys
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

from botocore.exceptions import ClientError

from cases_on_contact_wrapper import ConnectWrapper

# Add relative path to include demo_tools in this code example without need for setup.
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../.."))
import demo_tools.question as q  # noqa

logger = logging.getLogger(__name__)

MAX_CONTACTS_TO_CHECK = 20


# snippet-start:[python.example_code.connect.CasesOnContactScenario]
class CasesOnContactScenario:
    """Runs an interactive scenario demonstrating the Cases on Contact feature."""

    def __init__(self, connect_wrapper: ConnectWrapper) -> None:
        """
        Initializes the scenario with an Amazon Connect wrapper.

        :param connect_wrapper: An instance of ConnectWrapper.
        """
        self.connect_wrapper = connect_wrapper
        self.instance_id: Optional[str] = None

    def run(self, contact_id: Optional[str] = None) -> bool:
        """
        Runs the Cases on Contact scenario end to end.

        :param contact_id: An optional ContactId to describe directly.
        :return: True if the scenario succeeded, False if a lookup failed.
            Finding no active instance is not a failure.
        """
        print("=" * 68)
        print("Amazon Connect — Cases on Contact Scenario")
        print("=" * 68)
        print()

        # ----- Setup: find an active instance -----
        self.instance_id = self._setup()
        if self.instance_id is None:
            return True

        # ----- Determine which contact to describe -----
        if contact_id is None:
            contact_id = self._prompt_for_contact_id()

        if contact_id:
            # User supplied a ContactId — go straight to describe.
            succeeded = self._describe_and_display(contact_id)
        else:
            # Search for recent contacts and inspect them.
            succeeded = self._search_and_inspect()

        print()
        print("=" * 68)
        if succeeded:
            print("Scenario complete. No cleanup required (read-only operations).")
        else:
            print("Scenario ended without reading any contact.")
        print("=" * 68)
        return succeeded

    # ------------------------------------------------------------------
    # Setup
    # ------------------------------------------------------------------

    def _setup(self) -> Optional[str]:
        """
        Lists instances and returns an active instance ID. A single active
        instance is used automatically; with several, the user chooses one.

        :return: The active instance ID, or None if none found.
        """
        print("Step: Setup — listing Amazon Connect instances...")
        instances = self.connect_wrapper.list_instances()
        active_instances = [
            inst for inst in instances if inst.get("InstanceStatus") == "ACTIVE"
        ]

        if not active_instances:
            print(
                "\nNo active Amazon Connect instances found. "
                "An active instance with Amazon Connect Cases enabled is "
                "required to run this scenario."
            )
            return None

        if len(active_instances) == 1:
            selected = active_instances[0]
        else:
            # A contact ID is only valid in the instance that owns it, so
            # let the user choose instead of assuming the first instance.
            print(f"\nFound {len(active_instances)} active instances.")
            labels = [
                f"{inst.get('InstanceAlias', 'N/A')} (ID: {inst.get('Id', 'N/A')})"
                for inst in active_instances
            ]
            choice = q.choose("Which instance do you want to use? ", labels)
            selected = active_instances[choice]
        instance_id = selected.get("Id", "N/A")
        alias = selected.get("InstanceAlias", "N/A")
        print(f"\nUsing instance: {alias} (ID: {instance_id})")
        return instance_id

    # ------------------------------------------------------------------
    # Prompt
    # ------------------------------------------------------------------

    @staticmethod
    def _prompt_for_contact_id() -> Optional[str]:
        """
        Prompts the user for an optional ContactId.

        :return: A ContactId string, or None if the user skips.
        """
        print("\nYou can enter a ContactId of a contact that is linked to a case.")
        print("A contact linked to a case is the best input for this scenario.")
        user_input = q.ask(
            "Enter a ContactId (or press Enter to search for recent contacts): "
        ).strip()
        return user_input if user_input else None

    # ------------------------------------------------------------------
    # Step 1: Search contacts
    # ------------------------------------------------------------------

    def _search_and_inspect(self) -> bool:
        """
        Searches for recent contacts and describes them until one with cases
        is found (or the limit is reached).

        :return: True when the search completes normally, False if a lookup failed.
        """
        print("\nStep 1: Searching for contacts in the last 7 days...")
        end_time = datetime.now(timezone.utc)
        start_time = end_time - timedelta(days=7)

        contacts = self.connect_wrapper.search_contacts(
            instance_id=self.instance_id,
            start_time=start_time,
            end_time=end_time,
            max_items=MAX_CONTACTS_TO_CHECK,
        )

        if not contacts:
            print(
                "\nNo contacts found in the last 7 days. "
                "Try widening the time range or supply a ContactId directly."
            )
            return True

        print(
            f"\nFound {len(contacts)} contact(s). "
            f"Checking up to {MAX_CONTACTS_TO_CHECK} for associated cases..."
        )

        checked = 0
        read_without_cases = 0
        unread = 0
        for contact_summary in contacts[:MAX_CONTACTS_TO_CHECK]:
            cid = contact_summary.get("Id")
            if cid is None:
                continue
            checked += 1
            print(f"\n  Checking contact {checked}: {cid}")
            try:
                contact = self.connect_wrapper.describe_contact(
                    instance_id=self.instance_id, contact_id=cid
                )
            except ClientError:
                print("  Couldn't describe this contact. Skipping it.")
                unread += 1
                continue
            read_without_cases += 1
            cases = contact.get("Cases", [])
            if cases:
                print(f"\n  Contact {cid} has {len(cases)} associated case(s)!")
                self._display_cases(cases)
                return True

        if read_without_cases == 0 and unread > 0:
            print(
                f"\n{unread} contact(s) could not be read, so no cases could be "
                "checked. The likely cause is missing permissions on "
                "DescribeContact."
            )
            return False

        print(f"\nRead {read_without_cases} contact(s); none have associated cases.")
        if unread > 0:
            print(f"{unread} contact(s) could not be read.")
        print("Try supplying a ContactId of a contact that is linked to a case.")
        return True

    # ------------------------------------------------------------------
    # Step 2: Describe a single contact
    # ------------------------------------------------------------------

    def _describe_and_display(self, contact_id: str) -> bool:
        """
        Describes a single contact and displays its case associations.

        :param contact_id: The ContactId to describe.
        :return: True if the contact was read, False if the lookup failed.
        """
        print(f"\nStep 2: Describing contact {contact_id}...")
        try:
            contact = self.connect_wrapper.describe_contact(
                instance_id=self.instance_id, contact_id=contact_id
            )
        except ClientError as err:
            if err.response.get("Error", {}).get("Code") == "AccessDeniedException":
                print(
                    "  Access to that contact was denied. Check that your "
                    "credentials allow the connect:DescribeContact permission."
                )
            else:
                print(
                    "  Couldn't describe that contact. Check that the ContactId "
                    "belongs to this instance and is less than 24 months old."
                )
            return False

        channel = contact.get("Channel", "N/A")
        initiation = contact.get("InitiationMethod", "N/A")
        print(f"  Channel: {channel}")
        print(f"  Initiation method: {initiation}")

        cases = contact.get("Cases", [])
        if cases:
            print(f"\n  This contact has {len(cases)} associated case(s).")
            self._display_cases(cases)
        else:
            print("\n  No cases are associated with this contact.")
        return True

    # ------------------------------------------------------------------
    # Step 3: Display case information
    # ------------------------------------------------------------------

    @staticmethod
    def _display_cases(cases: List[Dict[str, Any]]) -> None:
        """
        Displays case IDs and reference numbers for the given case entries.

        :param cases: A list of case entry dictionaries from the Contact object.
        """
        print("\n  Associated cases:")
        print("  " + "-" * 60)
        for idx, case_entry in enumerate(cases, start=1):
            case_id = case_entry.get("CaseId", "N/A")
            ref_number = case_entry.get("CaseReferenceNumber", "N/A")
            print(f"  {idx}. Case ID:              {case_id}")
            print(f"     Case Reference Number: {ref_number}")
        print("  " + "-" * 60)


# snippet-end:[python.example_code.connect.CasesOnContactScenario]


def main() -> None:
    """Entry point for the Cases on Contact scenario."""
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    wrapper = ConnectWrapper.from_client()
    scenario = CasesOnContactScenario(wrapper)
    sys.exit(0 if scenario.run() else 1)


if __name__ == "__main__":
    main()
