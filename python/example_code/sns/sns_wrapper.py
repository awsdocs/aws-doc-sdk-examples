# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

"""
Wrapper classes for Amazon SNS and Amazon CloudWatch operations used in the
CloudWatch Alarm Notification scenario.

This module provides two wrapper classes:
  - SnsWrapper: Encapsulates Amazon SNS operations (create topic, subscribe,
    set topic attributes, publish, unsubscribe, delete topic).
  - CloudWatchWrapper: Encapsulates Amazon CloudWatch operations (put metric
    alarm, describe alarms, delete alarms).
"""

import logging
from typing import Any, Dict, List, Optional

import boto3
from botocore.exceptions import ClientError

logger = logging.getLogger(__name__)


# snippet-start:[python.example_code.sns.SnsCloudWatchWrapper.decl]
class SnsWrapper:
    """Encapsulates Amazon SNS operations for the CloudWatch alarm notification scenario."""

    def __init__(self, sns_client: Any) -> None:
        """
        Initialize the SnsWrapper.

        :param sns_client: A Boto3 Amazon SNS client.
        """
        self.sns_client = sns_client

    @classmethod
    def from_client(cls) -> "SnsWrapper":
        """
        Create an SnsWrapper instance using a default Boto3 SNS client.

        :return: An instance of SnsWrapper.
        """
        sns_client = boto3.client("sns")
        return cls(sns_client)

    # snippet-end:[python.example_code.sns.SnsCloudWatchWrapper.decl]

    def create_topic(self, topic_name: str) -> str:
        """
        Create a standard SNS topic.

        :param topic_name: The name for the new topic.
        :return: The ARN of the newly created topic.
        :raises ClientError: If the topic creation fails due to invalid parameters.
        """
        try:
            response = self.sns_client.create_topic(Name=topic_name)
            topic_arn = response["TopicArn"]
            logger.info("Created SNS topic '%s' with ARN: %s", topic_name, topic_arn)
            return topic_arn
        except ClientError as err:
            if err.response["Error"]["Code"] == "InvalidParameter":
                logger.error(
                    "Invalid parameter when creating topic '%s': %s",
                    topic_name,
                    err.response["Error"]["Message"],
                )
            raise

    def subscribe(
        self, topic_arn: str, protocol: str, endpoint: str
    ) -> str:
        """
        Subscribe an endpoint to an SNS topic.

        :param topic_arn: The ARN of the topic to subscribe to.
        :param protocol: The protocol for the subscription (e.g., 'email', 'sqs').
        :param endpoint: The endpoint that receives notifications.
        :return: The ARN of the subscription.
        :raises ClientError: If the subscription fails because the topic is not found.
        """
        try:
            response = self.sns_client.subscribe(
                TopicArn=topic_arn,
                Protocol=protocol,
                Endpoint=endpoint,
                ReturnSubscriptionArn=True,
            )
            subscription_arn = response["SubscriptionArn"]
            logger.info(
                "Subscribed %s endpoint '%s' to topic '%s'. Subscription ARN: %s",
                protocol,
                endpoint,
                topic_arn,
                subscription_arn,
            )
            return subscription_arn
        except ClientError as err:
            if err.response["Error"]["Code"] == "NotFound":
                logger.error(
                    "Topic '%s' not found when subscribing: %s",
                    topic_arn,
                    err.response["Error"]["Message"],
                )
            raise

    def set_topic_attributes(
        self, topic_arn: str, attribute_name: str, attribute_value: str
    ) -> None:
        """
        Set an attribute on an SNS topic.

        :param topic_arn: The ARN of the topic to modify.
        :param attribute_name: The name of the attribute to set.
        :param attribute_value: The value for the attribute.
        :raises ClientError: If the topic is not found.
        """
        try:
            self.sns_client.set_topic_attributes(
                TopicArn=topic_arn,
                AttributeName=attribute_name,
                AttributeValue=attribute_value,
            )
            logger.info(
                "Set attribute '%s' to '%s' on topic '%s'.",
                attribute_name,
                attribute_value,
                topic_arn,
            )
        except ClientError as err:
            if err.response["Error"]["Code"] == "NotFound":
                logger.error(
                    "Topic '%s' not found when setting attributes: %s",
                    topic_arn,
                    err.response["Error"]["Message"],
                )
            raise

    def publish(
        self,
        topic_arn: str,
        message: str,
        subject: Optional[str] = None,
    ) -> str:
        """
        Publish a message to an SNS topic.

        :param topic_arn: The ARN of the topic to publish to.
        :param message: The message body.
        :param subject: An optional subject line for email subscriptions.
        :return: The MessageId of the published message.
        :raises ClientError: If the topic is not found.
        """
        try:
            params = dict()
            params["TopicArn"] = topic_arn
            params["Message"] = message
            if subject is not None:
                params["Subject"] = subject
            response = self.sns_client.publish(**params)
            message_id = response["MessageId"]
            logger.info(
                "Published message to topic '%s'. MessageId: %s",
                topic_arn,
                message_id,
            )
            return message_id
        except ClientError as err:
            if err.response["Error"]["Code"] == "NotFound":
                logger.error(
                    "Topic '%s' not found when publishing: %s",
                    topic_arn,
                    err.response["Error"]["Message"],
                )
            raise

    def unsubscribe(self, subscription_arn: str) -> None:
        """
        Remove a subscription from an SNS topic.

        :param subscription_arn: The ARN of the subscription to remove.
        :raises ClientError: If the unsubscribe operation fails.
        """
        try:
            self.sns_client.unsubscribe(SubscriptionArn=subscription_arn)
            logger.info("Unsubscribed subscription '%s'.", subscription_arn)
        except ClientError:
            logger.exception(
                "Couldn't unsubscribe subscription '%s'.", subscription_arn
            )
            raise

    def delete_topic(self, topic_arn: str) -> None:
        """
        Delete an SNS topic. This also removes all subscriptions to the topic.

        :param topic_arn: The ARN of the topic to delete.
        :raises ClientError: If the delete operation fails.
        """
        try:
            self.sns_client.delete_topic(TopicArn=topic_arn)
            logger.info("Deleted SNS topic '%s'.", topic_arn)
        except ClientError:
            logger.exception("Couldn't delete topic '%s'.", topic_arn)
            raise


class CloudWatchWrapper:
    """Encapsulates Amazon CloudWatch operations for the alarm notification scenario."""

    def __init__(self, cloudwatch_client: Any) -> None:
        """
        Initialize the CloudWatchWrapper.

        :param cloudwatch_client: A Boto3 Amazon CloudWatch client.
        """
        self.cloudwatch_client = cloudwatch_client

    @classmethod
    def from_client(cls) -> "CloudWatchWrapper":
        """
        Create a CloudWatchWrapper instance using a default Boto3 CloudWatch client.

        :return: An instance of CloudWatchWrapper.
        """
        cloudwatch_client = boto3.client("cloudwatch")
        return cls(cloudwatch_client)

    def put_metric_alarm(
        self,
        alarm_name: str,
        alarm_description: str,
        metric_name: str,
        namespace: str,
        statistic: str,
        period: int,
        evaluation_periods: int,
        threshold: float,
        comparison_operator: str,
        alarm_actions: List[str],
        actions_enabled: bool = True,
        treat_missing_data: str = "notBreaching",
    ) -> None:
        """
        Create or update a CloudWatch metric alarm.

        :param alarm_name: The name of the alarm.
        :param alarm_description: A description of the alarm.
        :param metric_name: The name of the metric to monitor.
        :param namespace: The namespace for the metric.
        :param statistic: The statistic to apply (e.g., 'Average').
        :param period: The evaluation period in seconds.
        :param evaluation_periods: The number of periods to evaluate.
        :param threshold: The threshold value for the alarm.
        :param comparison_operator: The comparison operator (e.g., 'GreaterThanThreshold').
        :param alarm_actions: A list of ARNs to notify when the alarm fires.
        :param actions_enabled: Whether actions are enabled for the alarm.
        :param treat_missing_data: How to treat missing data points.
        :raises ClientError: If the alarm creation fails due to service limits.
        """
        try:
            self.cloudwatch_client.put_metric_alarm(
                AlarmName=alarm_name,
                AlarmDescription=alarm_description,
                ActionsEnabled=actions_enabled,
                AlarmActions=alarm_actions,
                MetricName=metric_name,
                Namespace=namespace,
                Statistic=statistic,
                Period=period,
                EvaluationPeriods=evaluation_periods,
                Threshold=threshold,
                ComparisonOperator=comparison_operator,
                TreatMissingData=treat_missing_data,
            )
            logger.info("Created CloudWatch alarm '%s'.", alarm_name)
        except ClientError as err:
            if err.response["Error"]["Code"] == "LimitExceededException":
                logger.error(
                    "Alarm limit exceeded when creating '%s': %s. "
                    "Consider deleting unused alarms and retrying.",
                    alarm_name,
                    err.response["Error"]["Message"],
                )
            raise

    def describe_alarms(self, alarm_names: List[str]) -> List[Dict[str, Any]]:
        """
        Describe one or more CloudWatch alarms by name.

        :param alarm_names: A list of alarm names to describe.
        :return: A list of alarm detail dictionaries.
        :raises ClientError: If the describe operation fails due to an invalid token.
        """
        try:
            response = self.cloudwatch_client.describe_alarms(
                AlarmNames=alarm_names
            )
            alarms = response.get("MetricAlarms", list())
            logger.info("Described %d alarm(s).", len(alarms))
            return alarms
        except ClientError as err:
            if err.response["Error"]["Code"] == "InvalidNextToken":
                logger.error(
                    "Invalid pagination token when describing alarms: %s",
                    err.response["Error"]["Message"],
                )
            raise

    def delete_alarms(self, alarm_names: List[str]) -> None:
        """
        Delete one or more CloudWatch alarms.

        :param alarm_names: A list of alarm names to delete.
        :raises ClientError: If the delete operation fails.
        """
        try:
            self.cloudwatch_client.delete_alarms(AlarmNames=alarm_names)
            logger.info("Deleted alarm(s): %s", ", ".join(alarm_names))
        except ClientError:
            logger.exception(
                "Couldn't delete alarm(s): %s", ", ".join(alarm_names)
            )
            raise
