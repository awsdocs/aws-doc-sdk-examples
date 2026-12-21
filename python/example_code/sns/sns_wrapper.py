# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

"""
Wrapper class for the Amazon SNS operations used in the CloudWatch Alarm
Notification scenario: create topic, subscribe, get subscription attributes, set topic
attributes, publish, unsubscribe, and delete topic.
"""

import logging
from typing import Any, Dict, Optional

import boto3
from botocore.exceptions import ClientError

logger = logging.getLogger(__name__)


# snippet-start:[python.example_code.sns.SnsAlarmWrapper]
class SnsWrapper:
    """Encapsulates Amazon SNS operations for the CloudWatch alarm notification scenario."""

    def __init__(self, sns_client: Any) -> None:
        """
        Initialize the SnsWrapper.

        :param sns_client: A Boto3 Amazon SNS client.
        """
        self.sns_client = sns_client

    @classmethod
    def from_client(cls, region_name: Optional[str] = None) -> "SnsWrapper":
        """
        Create an SnsWrapper instance using a default Boto3 SNS client.

        :param region_name: The AWS Region for the client. If not given, the
                            Region from your AWS configuration is used.

        :return: An instance of SnsWrapper.
        """
        sns_client = boto3.client("sns", region_name=region_name)
        return cls(sns_client)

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

    def subscribe(self, topic_arn: str, protocol: str, endpoint: str) -> str:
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

    def get_subscription_attributes(self, subscription_arn: str) -> Dict[str, str]:
        """
        Get the attributes of a subscription. For an email subscription, the
        `PendingConfirmation` attribute is "true" until the recipient confirms.

        :param subscription_arn: The ARN of the subscription.
        :return: The subscription attributes.
        :raises ClientError: If the subscription is not found.
        """
        try:
            response = self.sns_client.get_subscription_attributes(
                SubscriptionArn=subscription_arn
            )
            return response["Attributes"]
        except ClientError:
            logger.exception(
                "Couldn't get attributes of subscription '%s'.", subscription_arn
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
            params = {"TopicArn": topic_arn, "Message": message}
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


# snippet-end:[python.example_code.sns.SnsAlarmWrapper]
