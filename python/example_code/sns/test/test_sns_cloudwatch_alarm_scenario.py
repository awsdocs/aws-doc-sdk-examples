# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

"""
Integration tests for the Amazon SNS CloudWatch Alarm Notification scenario.

These tests run against real AWS services and verify the full workflow:
create topic, subscribe, set attributes, create alarm, publish, describe,
and clean up.

Usage:
    pytest test_sns_cloudwatch_alarm_scenario.py -v
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import logging
import time
from datetime import datetime, timezone

import boto3
import pytest
from botocore.exceptions import ClientError

from sns_wrapper import CloudWatchWrapper, SnsWrapper

logger = logging.getLogger(__name__)


@pytest.mark.integ
class TestCloudWatchAlarmNotificationScenario:
    """Integration tests for the SNS CloudWatch alarm notification scenario."""

    @pytest.fixture(autouse=True)
    def setup_clients(self):
        """Set up SNS and CloudWatch clients and wrappers for each test."""
        self.sns_client = boto3.client("sns")
        self.cw_client = boto3.client("cloudwatch")
        self.sns_wrapper = SnsWrapper(self.sns_client)
        self.cw_wrapper = CloudWatchWrapper(self.cw_client)
        self.topic_arn = None
        self.subscription_arn = None
        self.alarm_name = None

    def test_full_scenario(self):
        """
        Test the full CloudWatch alarm notification scenario end to end.

        Creates an SNS topic, subscribes an email endpoint, sets the topic
        display name, creates a CloudWatch alarm, publishes a test message,
        describes the alarm, and cleans up all resources.
        """
        timestamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
        topic_name = f"test-alarm-topic-{timestamp}"
        self.alarm_name = f"test-cpu-alarm-{timestamp}"
        email_endpoint = "test-integ@example.com"

        try:
            # Step 1 — Create an SNS topic
            self.topic_arn = self.sns_wrapper.create_topic(topic_name)
            assert self.topic_arn is not None
            assert "arn:aws:sns:" in self.topic_arn
            logger.info("Created topic: %s", self.topic_arn)

            # Step 2 — Subscribe an email endpoint
            self.subscription_arn = self.sns_wrapper.subscribe(
                topic_arn=self.topic_arn,
                protocol="email",
                endpoint=email_endpoint,
            )
            assert self.subscription_arn is not None
            logger.info("Subscription ARN: %s", self.subscription_arn)

            # Step 3 — Set topic display name
            self.sns_wrapper.set_topic_attributes(
                topic_arn=self.topic_arn,
                attribute_name="DisplayName",
                attribute_value="Test CloudWatch Alarms",
            )
            # Verify the attribute was set by getting topic attributes
            response = self.sns_client.get_topic_attributes(TopicArn=self.topic_arn)
            assert response["Attributes"]["DisplayName"] == "Test CloudWatch Alarms"
            logger.info("Display name set successfully.")

            # Step 4 — Create a CloudWatch metric alarm
            self.cw_wrapper.put_metric_alarm(
                alarm_name=self.alarm_name,
                alarm_description="Integration test alarm for CPU",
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
            logger.info("Created alarm: %s", self.alarm_name)

            # Step 5 — Publish a test notification
            message_id = self.sns_wrapper.publish(
                topic_arn=self.topic_arn,
                message="Integration test notification.",
                subject="Test Alert - Integration",
            )
            assert message_id is not None
            assert len(message_id) > 0
            logger.info("Published message: %s", message_id)

            # Step 6 — Describe the alarm to verify configuration
            alarms = self.cw_wrapper.describe_alarms(
                alarm_names=[self.alarm_name]
            )
            assert len(alarms) == 1
            alarm = alarms[0]
            assert alarm["AlarmName"] == self.alarm_name
            assert alarm["MetricName"] == "CPUUtilization"
            assert alarm["Namespace"] == "AWS/EC2"
            assert alarm["Threshold"] == 70.0
            assert alarm["ComparisonOperator"] == "GreaterThanThreshold"
            assert self.topic_arn in alarm["AlarmActions"]
            assert alarm["ActionsEnabled"] is True
            logger.info(
                "Alarm verified. State: %s", alarm.get("StateValue", "N/A")
            )

        finally:
            # Cleanup — always runs
            self._cleanup()

    def test_create_topic_and_delete(self):
        """Test that a topic can be created and then deleted."""
        timestamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
        topic_name = f"test-topic-create-del-{timestamp}"

        try:
            self.topic_arn = self.sns_wrapper.create_topic(topic_name)
            assert self.topic_arn is not None
            assert topic_name in self.topic_arn
        finally:
            if self.topic_arn is not None:
                try:
                    self.sns_wrapper.delete_topic(self.topic_arn)
                    logger.info("Cleaned up topic: %s", self.topic_arn)
                except ClientError:
                    logger.exception("Failed to clean up topic %s", self.topic_arn)

    def test_put_and_describe_alarm(self):
        """Test that an alarm can be created and described."""
        timestamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
        self.alarm_name = f"test-describe-alarm-{timestamp}"

        try:
            self.cw_wrapper.put_metric_alarm(
                alarm_name=self.alarm_name,
                alarm_description="Test alarm for describe",
                metric_name="CPUUtilization",
                namespace="AWS/EC2",
                statistic="Average",
                period=300,
                evaluation_periods=1,
                threshold=90.0,
                comparison_operator="GreaterThanThreshold",
                alarm_actions=list(),
                actions_enabled=False,
                treat_missing_data="notBreaching",
            )

            alarms = self.cw_wrapper.describe_alarms(
                alarm_names=[self.alarm_name]
            )
            assert len(alarms) == 1
            assert alarms[0]["AlarmName"] == self.alarm_name
            assert alarms[0]["Threshold"] == 90.0
        finally:
            if self.alarm_name is not None:
                try:
                    self.cw_wrapper.delete_alarms(
                        alarm_names=[self.alarm_name]
                    )
                    logger.info("Cleaned up alarm: %s", self.alarm_name)
                except ClientError:
                    logger.exception(
                        "Failed to clean up alarm %s", self.alarm_name
                    )

    def _cleanup(self):
        """Clean up all resources created during the test."""
        if self.alarm_name is not None:
            try:
                self.cw_wrapper.delete_alarms(alarm_names=[self.alarm_name])
                logger.info("Deleted alarm: %s", self.alarm_name)
            except ClientError:
                logger.exception("Failed to delete alarm %s", self.alarm_name)

        if self.subscription_arn is not None:
            try:
                self.sns_wrapper.unsubscribe(
                    subscription_arn=self.subscription_arn
                )
                logger.info("Unsubscribed: %s", self.subscription_arn)
            except ClientError:
                logger.exception(
                    "Failed to unsubscribe %s", self.subscription_arn
                )

        if self.topic_arn is not None:
            try:
                self.sns_wrapper.delete_topic(topic_arn=self.topic_arn)
                logger.info("Deleted topic: %s", self.topic_arn)
            except ClientError:
                logger.exception("Failed to delete topic %s", self.topic_arn)
