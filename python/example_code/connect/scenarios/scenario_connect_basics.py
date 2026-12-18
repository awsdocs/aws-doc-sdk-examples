# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

"""
Amazon Connect Basics scenario.

This scenario demonstrates how to programmatically build a complete Amazon Connect
cloud contact center. The workflow provisions an instance, configures business hours,
creates call queues and contact flows, sets up routing, onboards an agent, and then
tears everything down.

The scenario performs the following steps:
1. Create an Amazon Connect instance.
2. Wait for the instance to become active.
3. Create hours of operation.
4. Create a queue.
5. Create a contact flow.
6. Create a routing profile.
7. List security profiles and find the "Agent" profile.
8. Create an agent user.
9. Clean up: delete user, then delete instance.

Important: Amazon Connect enforces a limit on the total number of instances
that can be created or deleted within a 30-day period.
"""

import json
import logging
import sys
import os
import time
import uuid

import boto3

# Add the parent directory so the wrapper module can be imported.
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from connect_wrapper import ConnectWrapper

logger = logging.getLogger(__name__)


# snippet-start:[python.example_code.connect.ConnectScenario]
class ConnectScenario:
    """Runs an interactive Amazon Connect Basics scenario."""

    def __init__(self, connect_wrapper: ConnectWrapper) -> None:
        """
        Initializes the scenario.

        :param connect_wrapper: An instance of the ConnectWrapper class.
        """
        self.connect_wrapper = connect_wrapper
        self.instance_id = None
        self.instance_arn = None
        self.hours_of_operation_id = None
        self.queue_id = None
        self.contact_flow_id = None
        self.routing_profile_id = None
        self.agent_security_profile_id = None
        self.user_id = None

    def run_scenario(self) -> None:
        """Runs the full Amazon Connect Basics scenario."""
        print("-" * 68)
        print("Welcome to the Amazon Connect Basics Scenario!")
        print(
            "\nThis scenario provisions a fully functional cloud contact center,"
            "\nconfigures its operational components, creates an agent user,"
            "\nand then tears everything down."
        )
        print(
            "\nIMPORTANT: Amazon Connect enforces a limit on the total number of"
            "\ninstances that can be created or deleted within a 30-day period."
        )
        print("-" * 68)

        try:
            self._step_1_create_instance()
            self._step_2_wait_for_active()
            self._step_3_create_hours_of_operation()
            self._step_4_create_queue()
            self._step_5_create_contact_flow()
            self._step_6_create_routing_profile()
            self._step_7_list_security_profiles()
            self._step_8_create_user()
            self._print_summary()
        except Exception:
            logger.exception("An error occurred during the scenario.")
        finally:
            self._cleanup()

        print("\nAmazon Connect Basics scenario complete.")

    def _step_1_create_instance(self) -> None:
        """Step 1: Create an Amazon Connect instance."""
        print("\n--- Step 1: Create an Amazon Connect Instance ---")
        timestamp = time.strftime("%Y%m%d-%H%M%S")
        instance_alias = f"sdk-example-{timestamp}"
        print(f"Creating Amazon Connect instance with alias '{instance_alias}'...")

        result = self.connect_wrapper.create_instance(instance_alias=instance_alias)
        self.instance_id = result["Id"]
        self.instance_arn = result["Arn"]

        print("Instance creation initiated.")
        print(f"  Instance ID: {self.instance_id}")
        print(f"  Instance ARN: {self.instance_arn}")

    def _step_2_wait_for_active(self) -> None:
        """Step 2: Wait for the instance to become active."""
        print("\n--- Step 2: Wait for Instance to Become Active ---")
        print("Waiting for instance to become active...")

        instance = self.connect_wrapper.wait_for_instance_active(self.instance_id)

        access_url = instance.get("InstanceAccessUrl", "N/A")
        print("Instance is now active!")
        print(f"  Access URL: {access_url}")

    def _step_3_create_hours_of_operation(self) -> None:
        """Step 3: Create hours of operation."""
        print("\n--- Step 3: Create Hours of Operation ---")
        days = ["MONDAY", "TUESDAY", "WEDNESDAY", "THURSDAY", "FRIDAY"]
        config = list()
        for day in days:
            config.append(
                {
                    "Day": day,
                    "StartTime": {"Hours": 9, "Minutes": 0},
                    "EndTime": {"Hours": 17, "Minutes": 0},
                }
            )

        print("Creating hours of operation 'Example Hours' (Mon-Fri, 9 AM - 5 PM ET)...")
        result = self.connect_wrapper.create_hours_of_operation(
            instance_id=self.instance_id,
            name="Example Hours",
            description="Hours of operation created by SDK example",
            time_zone="America/New_York",
            config=config,
        )
        self.hours_of_operation_id = result["HoursOfOperationId"]
        print(f"  Hours of Operation ID: {self.hours_of_operation_id}")

    def _step_4_create_queue(self) -> None:
        """Step 4: Create a queue."""
        print("\n--- Step 4: Create a Queue ---")
        print("Creating queue 'Example Queue'...")
        result = self.connect_wrapper.create_queue(
            instance_id=self.instance_id,
            name="Example Queue",
            description="Queue created by SDK example",
            hours_of_operation_id=self.hours_of_operation_id,
        )
        self.queue_id = result["QueueId"]
        print(f"  Queue ID: {self.queue_id}")

    def _step_5_create_contact_flow(self) -> None:
        """Step 5: Create a contact flow."""
        print("\n--- Step 5: Create a Contact Flow ---")

        message_action_id = str(uuid.uuid4())
        disconnect_action_id = str(uuid.uuid4())

        flow_content = json.dumps(
            {
                "Version": "2019-10-30",
                "StartAction": message_action_id,
                "Actions": [
                    {
                        "Identifier": message_action_id,
                        "Type": "MessageParticipant",
                        "Transitions": {
                            "NextAction": disconnect_action_id,
                            "Errors": list(),
                            "Conditions": list(),
                        },
                        "Parameters": {
                            "Text": "Thank you for calling. This is a sample contact flow created by the AWS SDK."
                        },
                    },
                    {
                        "Identifier": disconnect_action_id,
                        "Type": "DisconnectParticipant",
                        "Transitions": dict(),
                        "Parameters": dict(),
                    },
                ],
            }
        )

        print("Creating contact flow 'Example Contact Flow'...")
        result = self.connect_wrapper.create_contact_flow(
            instance_id=self.instance_id,
            name="Example Contact Flow",
            description="Contact flow created by SDK example",
            flow_type="CONTACT_FLOW",
            content=flow_content,
        )
        self.contact_flow_id = result["ContactFlowId"]
        print(f"  Contact Flow ID: {self.contact_flow_id}")

    def _step_6_create_routing_profile(self) -> None:
        """Step 6: Create a routing profile."""
        print("\n--- Step 6: Create a Routing Profile ---")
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
                "QueueReference": {
                    "QueueId": self.queue_id,
                    "Channel": "VOICE",
                },
                "Priority": 1,
                "Delay": 0,
            }
        ]

        print("Creating routing profile 'Example Routing Profile'...")
        result = self.connect_wrapper.create_routing_profile(
            instance_id=self.instance_id,
            name="Example Routing Profile",
            description="Routing profile created by SDK example",
            default_outbound_queue_id=self.queue_id,
            media_concurrencies=media_concurrencies,
            queue_configs=queue_configs,
        )
        self.routing_profile_id = result["RoutingProfileId"]
        print(f"  Routing Profile ID: {self.routing_profile_id}")

    def _step_7_list_security_profiles(self) -> None:
        """Step 7: List security profiles and find the Agent profile."""
        print("\n--- Step 7: List Security Profiles ---")
        print("Listing security profiles...")
        profiles = self.connect_wrapper.list_security_profiles(self.instance_id)

        print(f"  Found {len(profiles)} security profiles:")
        for profile in profiles:
            name = profile.get("Name", "Unknown")
            profile_id = profile.get("Id", "Unknown")
            marker = "  <-- Using this" if name == "Agent" else ""
            print(f"    - {name} (ID: {profile_id}){marker}")
            if name == "Agent":
                self.agent_security_profile_id = profile_id

        if not self.agent_security_profile_id:
            raise RuntimeError(
                "Could not find the 'Agent' security profile. Cannot create user."
            )

    def _step_8_create_user(self) -> None:
        """Step 8: Create an agent user."""
        print("\n--- Step 8: Create an Agent User ---")
        print("Creating agent user 'example-agent'...")
        result = self.connect_wrapper.create_user(
            instance_id=self.instance_id,
            username="example-agent",
            password="ExAmPlE!1234",
            identity_info={"FirstName": "Example", "LastName": "Agent"},
            phone_config={
                "PhoneType": "SOFT_PHONE",
                "AutoAccept": False,
                "AfterContactWorkTimeLimit": 10,
            },
            security_profile_ids=[self.agent_security_profile_id],
            routing_profile_id=self.routing_profile_id,
        )
        self.user_id = result["UserId"]
        print(f"  User ID: {self.user_id}")
        print(f"  User ARN: {result['UserArn']}")

    def _print_summary(self) -> None:
        """Prints a summary of the contact center setup."""
        print("\n" + "=" * 50)
        print("Contact center setup is complete! The instance has:")
        print("  - Hours of operation (Mon-Fri, 9 AM - 5 PM ET)")
        print("  - A contact queue")
        print("  - A published contact flow")
        print("  - A routing profile linking the queue to voice channel")
        print("  - An agent user ready to handle calls")
        print("=" * 50)

    def _cleanup(self) -> None:
        """Cleans up all resources created during the scenario."""
        print("\n--- Cleanup ---")

        # Step 9: Delete user
        if self.user_id and self.instance_id:
            try:
                print("Deleting agent user 'example-agent'...")
                self.connect_wrapper.delete_user(self.instance_id, self.user_id)
                print("  User deleted successfully.")
            except Exception:
                logger.warning("Could not delete user %s.", self.user_id)

        # Step 10: Delete instance
        if self.instance_id:
            try:
                print("Deleting Amazon Connect instance...")
                self.connect_wrapper.delete_instance(self.instance_id)
                print("  Instance deleted successfully.")
            except Exception:
                logger.warning("Could not delete instance %s.", self.instance_id)


# snippet-end:[python.example_code.connect.ConnectScenario]


def main() -> None:
    """Entry point for the scenario."""
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    connect_wrapper = ConnectWrapper.from_client()
    scenario = ConnectScenario(connect_wrapper)
    scenario.run_scenario()


if __name__ == "__main__":
    main()
