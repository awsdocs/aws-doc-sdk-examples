# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

"""
Amazon Connect DescribeContact API — Contact Lens Conversational Analytics Scenario

This scenario demonstrates how to use the DescribeContact API to retrieve the
Contact Lens conversational analytics configuration for a completed contact.
The example walks through:

1. Listing Amazon Connect instances and selecting one.
2. Obtaining a contact ID (from user input).
3. Calling DescribeContact to retrieve the contact details.
4. Extracting and inspecting the Contact Lens analytics configuration:
   - Language configuration
   - Redaction configuration
   - Sentiment configuration
   - Summary configuration
   - Channel configuration
5. Displaying the full analytics configuration summary.

No cleanup is required because DescribeContact is a read-only GET operation.
"""

import logging
import sys

import boto3
from botocore.exceptions import ClientError

from aws_connect_wrapper import ConnectWrapper

logger = logging.getLogger(__name__)


# snippet-start:[python.example_code.connect.Scenario_DescribeContactContactLens]
def run_scenario(connect_wrapper: ConnectWrapper) -> None:
    """
    Runs the DescribeContact Contact Lens analytics scenario.

    :param connect_wrapper: An instance of ConnectWrapper.
    """
    print("=" * 72)
    print("Welcome to the Amazon Connect DescribeContact — Contact Lens")
    print("Conversational Analytics Configuration Demo")
    print("=" * 72)
    print()
    print(
        "This scenario demonstrates how to retrieve the Contact Lens\n"
        "conversational analytics configuration from the DescribeContact API.\n"
    )

    # ---- Step 1: List instances and pick one ----
    print("-" * 72)
    print("Step 1: Identify your Amazon Connect instance")
    print("-" * 72)

    try:
        instances = connect_wrapper.list_instances()
    except ClientError:
        print(
            "ERROR: Could not list Amazon Connect instances. "
            "Please check your IAM permissions and try again."
        )
        return

    if not instances:
        print(
            "No Amazon Connect instances found in this account/region.\n"
            "Please create an instance with Contact Lens enabled and try again."
        )
        return

    active_instances = [
        inst for inst in instances if inst.get("InstanceStatus") == "ACTIVE"
    ]
    if not active_instances:
        print("No ACTIVE Amazon Connect instances found. Exiting.")
        return

    print(f"\nFound {len(active_instances)} active Connect instance(s):\n")
    for idx, inst in enumerate(active_instances, start=1):
        alias = inst.get("InstanceAlias", "N/A")
        inst_id = inst.get("Id", "N/A")
        print(f"  {idx}. {alias}  (ID: {inst_id})")

    instance_id = None
    if len(active_instances) == 1:
        instance_id = active_instances[0]["Id"]
        print(f"\nUsing the only available instance: {instance_id}")
    else:
        while instance_id is None:
            choice = input(
                f"\nSelect an instance (1-{len(active_instances)}): "
            ).strip()
            try:
                index = int(choice) - 1
                if 0 <= index < len(active_instances):
                    instance_id = active_instances[index]["Id"]
                else:
                    print("Invalid selection. Please try again.")
            except ValueError:
                print("Please enter a number.")

    # ---- Step 2: Get contact ID ----
    print()
    print("-" * 72)
    print("Step 2: Provide a contact ID")
    print("-" * 72)
    print(
        "\nYou need a Contact ID for a completed contact that had Contact Lens\n"
        "analytics enabled. You can find this in contact search, contact event\n"
        "streams, or contact trace records.\n"
    )

    contact_id = input("Enter the Contact ID: ").strip()
    if not contact_id:
        print("No contact ID provided. Exiting.")
        return

    # ---- Step 3: Call DescribeContact ----
    print()
    print("-" * 72)
    print("Step 3: Call DescribeContact to retrieve contact details")
    print("-" * 72)

    try:
        contact = connect_wrapper.describe_contact(instance_id, contact_id)
    except ClientError as err:
        error_code = err.response["Error"]["Code"]
        if error_code == "ResourceNotFoundException":
            print(
                f"\nERROR: Contact '{contact_id}' or instance '{instance_id}' "
                "was not found.\n"
                "Verify that:\n"
                "  - The contact ID is valid.\n"
                "  - The contact has not expired (retained for 24 months).\n"
                "  - The instance ID is correct.\n"
            )
        else:
            print(f"\nERROR: {err.response['Error']['Message']}")
        return

    print(f"\nSuccessfully retrieved contact: {contact.get('Id', 'N/A')}")
    print(f"  Channel       : {contact.get('Channel', 'N/A')}")
    print(f"  Initiation    : {contact.get('InitiationMethod', 'N/A')}")

    # ---- Step 4: Extract analytics configuration ----
    print()
    print("-" * 72)
    print("Step 4: Extract the Contact Lens analytics configuration")
    print("-" * 72)

    config = ConnectWrapper.extract_analytics_configuration(contact)
    if config is None:
        print(
            "\nNo Contact Lens analytics configuration found for this contact.\n"
            "This means the contact was not processed through a contact flow\n"
            "that included the 'Set recording and analytics behavior' block\n"
            "with Contact Lens analytics enabled."
        )
        return

    enabled = ConnectWrapper.is_analytics_enabled(config)
    print(f"\n  Analytics Enabled: {enabled}")

    # ---- Step 5: Inspect language configuration ----
    print()
    print("-" * 72)
    print("Step 5: Inspect language configuration")
    print("-" * 72)

    lang_config = ConnectWrapper.inspect_language_configuration(config)
    locale = lang_config.get("LanguageLocale", None)
    locales = lang_config.get("LanguageLocales", list())
    print(f"\n  Language Locale  : {locale if locale else 'Not set'}")
    if locales:
        print(f"  Language Locales : {', '.join(locales)}")
    else:
        print("  Language Locales : None configured")

    # ---- Step 6: Inspect redaction configuration ----
    print()
    print("-" * 72)
    print("Step 6: Inspect redaction configuration")
    print("-" * 72)

    redaction = ConnectWrapper.inspect_redaction_configuration(config)
    print(f"\n  Behavior  : {redaction.get('Behavior', 'N/A')}")
    print(f"  Policy    : {redaction.get('Policy', 'N/A')}")
    entities = redaction.get("Entities", list())
    if entities:
        print(f"  Entities  : {', '.join(entities)}")
    else:
        print("  Entities  : None specified")
    print(f"  Mask Mode : {redaction.get('MaskMode', 'N/A')}")

    # ---- Step 7: Inspect sentiment configuration ----
    print()
    print("-" * 72)
    print("Step 7: Inspect sentiment configuration")
    print("-" * 72)

    sentiment = ConnectWrapper.inspect_sentiment_configuration(config)
    print(f"\n  Behavior : {sentiment.get('Behavior', 'N/A')}")

    # ---- Step 8: Inspect summary configuration ----
    print()
    print("-" * 72)
    print("Step 8: Inspect summary configuration")
    print("-" * 72)

    summary = ConnectWrapper.inspect_summary_configuration(config)
    modes = summary.get("SummaryModes", list())
    if modes:
        print(f"\n  Summary Modes : {', '.join(modes)}")
    else:
        print("\n  Summary Modes : None configured")

    # ---- Step 9: Inspect channel configuration ----
    print()
    print("-" * 72)
    print("Step 9: Inspect channel configuration")
    print("-" * 72)

    channel = ConnectWrapper.inspect_channel_configuration(config)
    analytics_modes = channel.get("AnalyticsModes", list())
    if analytics_modes:
        print(f"\n  Analytics Modes : {', '.join(analytics_modes)}")
    else:
        print("\n  Analytics Modes : None configured")

    # ---- Step 10: Summary ----
    print()
    print("=" * 72)
    print("Contact Lens Analytics Configuration — Summary")
    print("=" * 72)
    print(f"  Contact ID         : {contact.get('Id', 'N/A')}")
    print(f"  Analytics Enabled  : {enabled}")
    print(f"  Language Locale    : {locale if locale else 'Not set'}")
    print(f"  Redaction Behavior : {redaction.get('Behavior', 'N/A')}")
    print(f"  Redaction Policy   : {redaction.get('Policy', 'N/A')}")
    print(f"  Sentiment Behavior : {sentiment.get('Behavior', 'N/A')}")
    print(
        f"  Summary Modes      : "
        f"{', '.join(modes) if modes else 'None configured'}"
    )
    print(
        f"  Analytics Modes    : "
        f"{', '.join(analytics_modes) if analytics_modes else 'None configured'}"
    )
    print()
    print("No cleanup is required — DescribeContact is a read-only operation.")
    print()
    print("Scenario complete!")


# snippet-end:[python.example_code.connect.Scenario_DescribeContactContactLens]


def main() -> None:
    """Entry point for running the scenario."""
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    connect_wrapper = ConnectWrapper.from_client()
    run_scenario(connect_wrapper)


if __name__ == "__main__":
    main()
