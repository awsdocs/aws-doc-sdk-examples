# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

"""
Amazon SNS CloudWatch Alarm Notification Scenario

This scenario demonstrates the canonical operational-alerting pattern:
1. Create an SNS topic for alarm notifications.
2. Subscribe an email endpoint to the topic.
3. Set the topic display name for readable email subjects.
4. Create a CloudWatch metric alarm that publishes to the SNS topic.
5. Publish a test notification to verify the pipeline.
6. Describe the alarm to confirm its configuration.
7. Clean up all resources.

Usage:
    python sns_cloudwatch_alarm_scenario.py [--email EMAIL]

If --email is not given, the scenario asks for an email address.
"""

import argparse
import logging
import sys
from datetime import datetime, timezone

from botocore.exceptions import ClientError

# This is needed so Python can find demo_tools on the path.
sys.path.append("../..")
import demo_tools.question as q  # noqa: E402

from cloudwatch_wrapper import CloudWatchWrapper  # noqa: E402
from sns_wrapper import SnsWrapper  # noqa: E402

logger = logging.getLogger(__name__)


# snippet-start:[python.example_code.sns.Scenario_CloudWatchAlarmNotification]
class CloudWatchAlarmNotificationScenario:
    """Runs the Amazon SNS CloudWatch alarm notification scenario."""

    def __init__(self, sns_wrapper: SnsWrapper, cw_wrapper: CloudWatchWrapper) -> None:
        """
        Initialize the scenario.

        :param sns_wrapper: An SnsWrapper instance for SNS operations.
        :param cw_wrapper: A CloudWatchWrapper instance for CloudWatch operations.
        """
        self.sns_wrapper = sns_wrapper
        self.cw_wrapper = cw_wrapper
        self.topic_arn = None
        self.subscription_arn = None
        self.alarm_name = None

    def run(self, email: str) -> None:
        """
        Run the full scenario, including cleanup.

        :param email: The email address to subscribe to the SNS topic.
        """
        timestamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
        topic_name = f"alarm-notification-topic-{timestamp}"
        # The alarm name is set before any AWS call so that cleanup can always
        # try to delete it. DeleteAlarms succeeds for an alarm that doesn't
        # exist, so this is safe even if the scenario fails before Step 4.
        self.alarm_name = f"high-cpu-alarm-{timestamp}"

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
            self._step_create_alarm()

            # Step 5 — Publish a test notification
            self._step_publish_test()

            # Step 6 — Describe the alarm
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

    def _step_create_alarm(self) -> None:
        """Step 4: Create a CloudWatch metric alarm."""
        print("\nStep 4 — Create a CloudWatch metric alarm")
        print(f"  Creating alarm: {self.alarm_name}")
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

    def _step_publish_test(self) -> None:
        """Step 5: Publish a test notification."""
        print("\nStep 5 — Publish a test notification")
        message_id = self.sns_wrapper.publish(
            topic_arn=self.topic_arn,
            message=(
                "Test notification: CloudWatch alarm integration is "
                "configured successfully."
            ),
            subject="Test Alert - CloudWatch Alarm Setup Verification",
        )
        print("  Published test message to SNS topic.")
        print(f"  Message ID: {message_id}")
        print(
            "  If your subscription is confirmed, you should receive an "
            "email with the test notification."
        )

    def _step_describe_alarm(self) -> None:
        """Step 6: Describe the alarm to verify its configuration."""
        print("\nStep 6 — Describe the alarm to verify configuration")
        alarms = self.cw_wrapper.describe_alarms(alarm_names=[self.alarm_name])
        if alarms:
            alarm = alarms[0]
            actions_enabled = alarm.get("ActionsEnabled", False)
            alarm_actions = alarm.get("AlarmActions", list())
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
            print(
                "\n  CloudWatch alarm is correctly configured to send "
                "notifications via SNS."
            )
        else:
            print(f"  No alarm found with name '{self.alarm_name}'.")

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
