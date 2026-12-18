# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

"""
Amazon SNS CloudWatch Alarm Notification Scenario

This scenario demonstrates the canonical operational-alerting pattern:
1. Create an SNS topic for alarm notifications.
2. Subscribe an email endpoint to the topic.
3. Set the topic display name for readable email subjects.
4. Create a CloudWatch metric alarm that publishes to the SNS topic.
5. Wait for the email subscription to be confirmed.
6. Publish a test notification directly to the topic.
7. Describe the alarm and verify that it publishes to the topic.
8. Clean up all resources.

Usage:
    python sns_cloudwatch_alarm_scenario.py [--email EMAIL]

If --email is not given, the scenario asks for an email address.
"""

import argparse
import logging
import sys
import time
import uuid
from typing import Callable

from botocore.exceptions import ClientError

# This is needed so Python can find demo_tools on the path.
sys.path.append("../..")
import demo_tools.question as q  # noqa: E402

from cloudwatch_wrapper import CloudWatchWrapper  # noqa: E402
from sns_wrapper import SnsWrapper  # noqa: E402

logger = logging.getLogger(__name__)


# snippet-start:[python.example_code.sns.Scenario_CloudWatchAlarmNotification]
class AlarmVerificationError(Exception):
    """Raised when the alarm is not configured to notify the scenario's topic."""


class CloudWatchAlarmNotificationScenario:
    """Runs the Amazon SNS CloudWatch alarm notification scenario."""

    def __init__(
        self,
        sns_wrapper: SnsWrapper,
        cw_wrapper: CloudWatchWrapper,
        confirmation_timeout: float = 300,
        poll_interval: float = 5,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        """
        Initialize the scenario.

        :param sns_wrapper: An SnsWrapper instance for SNS operations.
        :param cw_wrapper: A CloudWatchWrapper instance for CloudWatch operations.
        :param confirmation_timeout: The seconds to wait for the email
                                     subscription to be confirmed.
        :param poll_interval: The seconds between confirmation checks.
        :param sleep: The function used to wait between checks.
        """
        self.sns_wrapper = sns_wrapper
        self.cw_wrapper = cw_wrapper
        self.confirmation_timeout = confirmation_timeout
        self.poll_interval = poll_interval
        self._sleep = sleep
        self.topic_arn = None
        self.subscription_arn = None
        self.alarm_name = None

    @staticmethod
    def _new_run_suffix() -> str:
        """Return a random suffix that makes this run's resource names unique."""
        return uuid.uuid4().hex[:12]

    def run(self, email: str) -> None:
        """
        Run the full scenario, including cleanup.

        :param email: The email address to subscribe to the SNS topic.
        """
        # A random suffix keeps two runs that start at the same time from
        # sharing a topic or alarm. CreateTopic returns the existing topic when
        # the name is already in use, so a shared name would let one run's
        # cleanup delete the other run's resources.
        suffix = self._new_run_suffix()
        topic_name = f"alarm-notification-topic-{suffix}"
        alarm_name = f"high-cpu-alarm-{suffix}"
        # Cleanup only deletes resources this run started to create, so these
        # stay None until the matching step runs.
        self.topic_arn = None
        self.subscription_arn = None
        self.alarm_name = None

        print("-" * 68)
        print("Welcome to the Amazon SNS CloudWatch Alarm Notification Scenario!")
        print("-" * 68)

        try:
            # Step 1 — Create an SNS topic
            self._step_create_topic(topic_name)

            # Step 2 — Subscribe an email endpoint
            self._step_subscribe(email)

            # Step 3 — Set topic display name
            self._step_set_display_name()

            # Step 4 — Create a CloudWatch metric alarm
            self._step_create_alarm(alarm_name)

            # Step 5 — Wait for the email subscription to be confirmed
            confirmed = self._step_wait_for_confirmation()

            # Step 6 — Publish a test notification
            if confirmed:
                self._step_publish_test()
            else:
                print("\nStep 6 — Publish a test notification")
                print(
                    "  Skipped, because the subscription is not confirmed and "
                    "SNS does not deliver to unconfirmed email subscriptions."
                )

            # Step 7 — Describe the alarm and verify it
            self._step_describe_alarm()

        finally:
            # Cleanup — always runs, even if an error occurs
            self._cleanup()

    def _step_create_topic(self, topic_name: str) -> None:
        """Step 1: Create an SNS topic."""
        print("\nStep 1 — Create an SNS topic")
        print(f"  Creating SNS topic: {topic_name}")
        self.topic_arn = self.sns_wrapper.create_topic(topic_name)
        print(f"  Created SNS topic: {topic_name}")
        print(f"  Topic ARN: {self.topic_arn}")

    def _step_subscribe(self, email: str) -> None:
        """Step 2: Subscribe an email endpoint to the topic."""
        print("\nStep 2 — Subscribe an email endpoint to the topic")
        print(f"  Subscribing endpoint: {email}")
        self.subscription_arn = self.sns_wrapper.subscribe(
            topic_arn=self.topic_arn,
            protocol="email",
            endpoint=email,
        )
        print("  Subscribed email endpoint to topic.")
        print(f"  Subscription ARN: {self.subscription_arn}")
        print(
            "  NOTE: If you used a real email address, check your inbox and "
            "confirm the subscription to receive notifications."
        )

    def _step_set_display_name(self) -> None:
        """Step 3: Set the topic display name."""
        print("\nStep 3 — Set topic display name")
        display_name = "CloudWatch Alarms"
        self.sns_wrapper.set_topic_attributes(
            topic_arn=self.topic_arn,
            attribute_name="DisplayName",
            attribute_value=display_name,
        )
        print(f'  Set topic display name to "{display_name}".')
        print(
            f'  Email notifications from this topic will show "{display_name}" '
            "as the sender."
        )

    def _step_create_alarm(self, alarm_name: str) -> None:
        """Step 4: Create a CloudWatch metric alarm."""
        print("\nStep 4 — Create a CloudWatch metric alarm")
        print(f"  Creating alarm: {alarm_name}")
        # Track the alarm for cleanup from the moment this run calls
        # PutMetricAlarm, even if the call fails after the alarm is created.
        self.alarm_name = alarm_name
        # These values show a common operational alarm: average EC2 CPU above
        # 70 percent over one 5-minute period. The alarm needs no EC2 instance
        # to exist, so the scenario can run in any account.
        self.cw_wrapper.put_metric_alarm(
            alarm_name=self.alarm_name,
            alarm_description="Alarm when CPU exceeds 70 percent",
            metric_name="CPUUtilization",
            namespace="AWS/EC2",
            statistic="Average",
            period=300,
            evaluation_periods=1,
            threshold=70.0,
            comparison_operator="GreaterThanThreshold",
            alarm_actions=[self.topic_arn],
            actions_enabled=True,
            treat_missing_data="notBreaching",
        )
        print(f"  Created CloudWatch alarm: {self.alarm_name}")
        print(f"  Alarm action: Publish to SNS topic {self.topic_arn}")
        print(
            "  The alarm will trigger when CPUUtilization > 70% for "
            "1 evaluation period of 5 minutes."
        )
        print(
            "  NOTE: The alarm starts in INSUFFICIENT_DATA state until "
            "metric data is available."
        )

    def _step_wait_for_confirmation(self) -> bool:
        """
        Step 5: Wait for the email subscription to be confirmed. SNS delivers
        to an email endpoint only after the recipient confirms.

        :return: True if the subscription was confirmed, False if the wait
                 timed out or the user skipped it.
        """
        print("\nStep 5 — Wait for the email subscription to be confirmed")
        print(
            "  SNS sent a confirmation email. Open it and choose "
            '"Confirm subscription".'
        )
        print(
            f"  Waiting up to {self.confirmation_timeout:g} seconds. "
            "Press Ctrl+C to skip waiting and the test message."
        )
        checks = max(1, int(self.confirmation_timeout / self.poll_interval))
        try:
            for check in range(checks):
                attributes = self.sns_wrapper.get_subscription_attributes(
                    self.subscription_arn
                )
                if attributes.get("PendingConfirmation") == "false":
                    print("  The subscription is confirmed.")
                    return True
                if check < checks - 1:
                    self._sleep(self.poll_interval)
        except KeyboardInterrupt:
            print("\n  Skipped waiting for the confirmation.")
            return False
        print("  Timed out. The subscription is still pending confirmation.")
        return False

    def _step_publish_test(self) -> None:
        """Step 6: Publish a test notification."""
        print("\nStep 6 — Publish a test notification")
        message_id = self.sns_wrapper.publish(
            topic_arn=self.topic_arn,
            message=(
                "This test message was sent directly by Amazon SNS with the "
                "Publish action. It was not sent by the CloudWatch alarm. It "
                "shows that the topic delivers email to this address."
            ),
            subject="Test Alert - SNS Topic Delivery Check",
        )
        print("  Published test message directly to the SNS topic.")
        print(f"  Message ID: {message_id}")
        print(
            "  You should receive an email with the test message. The alarm "
            "itself has not fired."
        )

    def _step_describe_alarm(self) -> None:
        """
        Step 7: Describe the alarm and verify that it exists, that its actions
        are enabled, and that it publishes to this run's topic.

        :raises AlarmVerificationError: If the alarm is not configured to
                                        notify the topic.
        """
        print("\nStep 7 — Describe the alarm and verify its configuration")
        alarms = self.cw_wrapper.describe_alarms(alarm_names=[self.alarm_name])
        alarm = next((a for a in alarms if a.get("AlarmName") == self.alarm_name), None)
        if alarm is None:
            raise self._verification_error(
                f"No alarm found with name '{self.alarm_name}'."
            )

        actions_enabled = alarm.get("ActionsEnabled", False)
        alarm_actions = alarm.get("AlarmActions", [])
        print("  Alarm Details:")
        print(f"    Name: {alarm.get('AlarmName', 'N/A')}")
        print(f"    State: {alarm.get('StateValue', 'N/A')}")
        print(
            f"    Metric: {alarm.get('Namespace', 'N/A')} - "
            f"{alarm.get('MetricName', 'N/A')}"
        )
        print(
            f"    Condition: {alarm.get('Statistic', 'N/A')} > "
            f"{alarm.get('Threshold', 'N/A')} over "
            f"{alarm.get('EvaluationPeriods', 'N/A')} period(s) of "
            f"{alarm.get('Period', 'N/A')} seconds"
        )
        print(f"    Actions enabled: {actions_enabled}")
        print(f"    Alarm actions: {', '.join(alarm_actions)}")

        if not actions_enabled:
            raise self._verification_error("The alarm's actions are disabled.")
        if self.topic_arn not in alarm_actions:
            raise self._verification_error(
                f"The alarm does not publish to this run's topic {self.topic_arn}."
            )
        print(
            "\n  CloudWatch alarm is correctly configured to send "
            "notifications via SNS."
        )

    @staticmethod
    def _verification_error(reason: str) -> AlarmVerificationError:
        """Report a failed alarm check and return the error to raise."""
        print(f"\n  Verification failed: {reason}")
        return AlarmVerificationError(reason)

    def _cleanup(self) -> None:
        """Clean up all resources created by the scenario."""
        print("\nCleaning up resources...")
        failures = 0

        # Delete the CloudWatch alarm
        if self.alarm_name is not None:
            try:
                self.cw_wrapper.delete_alarms(alarm_names=[self.alarm_name])
                print(f"  Deleted CloudWatch alarm: {self.alarm_name}")
            except ClientError:
                failures += 1
                logger.exception("Failed to delete alarm '%s'.", self.alarm_name)

        # Remove the subscription
        if self.subscription_arn is not None:
            try:
                self.sns_wrapper.unsubscribe(subscription_arn=self.subscription_arn)
                print(f"  Removed subscription: {self.subscription_arn}")
            except ClientError:
                failures += 1
                logger.exception("Failed to unsubscribe '%s'.", self.subscription_arn)

        # Delete the SNS topic
        if self.topic_arn is not None:
            try:
                self.sns_wrapper.delete_topic(topic_arn=self.topic_arn)
                print(f"  Deleted SNS topic: {self.topic_arn}")
            except ClientError:
                failures += 1
                logger.exception("Failed to delete topic '%s'.", self.topic_arn)

        if failures == 0:
            print("  All resources cleaned up successfully.")
        else:
            print(
                f"  Cleanup finished with {failures} error(s). "
                "Check the logs and delete any remaining resources manually."
            )


# snippet-end:[python.example_code.sns.Scenario_CloudWatchAlarmNotification]


def main() -> None:
    """Parse arguments and run the scenario."""
    parser = argparse.ArgumentParser(
        description="Amazon SNS CloudWatch Alarm Notification Scenario"
    )
    parser.add_argument(
        "--email",
        help="Email address for the SNS subscription. If omitted, you are asked for one.",
    )
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")

    email = args.email
    if email is None:
        email = q.ask("Enter an email address to receive notifications: ", q.non_empty)

    scenario = CloudWatchAlarmNotificationScenario(
        SnsWrapper.from_client(), CloudWatchWrapper.from_client()
    )
    scenario.run(email=email)


if __name__ == "__main__":
    main()
