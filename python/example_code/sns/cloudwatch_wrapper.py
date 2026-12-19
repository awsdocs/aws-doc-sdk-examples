# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

"""
Wrapper class for the Amazon CloudWatch operations used in the CloudWatch Alarm
Notification scenario: put metric alarm, describe alarms, and delete alarms.
"""

import logging
from typing import Any, Dict, List, Optional

import boto3
from botocore.exceptions import ClientError

logger = logging.getLogger(__name__)


# snippet-start:[python.example_code.cloudwatch.CloudWatchAlarmWrapper]
class CloudWatchWrapper:
    """Encapsulates Amazon CloudWatch operations for the alarm notification scenario."""

    def __init__(self, cloudwatch_client: Any) -> None:
        """
        Initialize the CloudWatchWrapper.

        :param cloudwatch_client: A Boto3 Amazon CloudWatch client.
        """
        self.cloudwatch_client = cloudwatch_client

    @classmethod
    def from_client(cls, region_name: Optional[str] = None) -> "CloudWatchWrapper":
        """
        Create a CloudWatchWrapper instance using a default Boto3 CloudWatch client.

        :param region_name: The AWS Region for the client. If not given, the
                            Region from your AWS configuration is used.

        :return: An instance of CloudWatchWrapper.
        """
        cloudwatch_client = boto3.client("cloudwatch", region_name=region_name)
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
            response = self.cloudwatch_client.describe_alarms(AlarmNames=alarm_names)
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
            logger.exception("Couldn't delete alarm(s): %s", ", ".join(alarm_names))
            raise


# snippet-end:[python.example_code.cloudwatch.CloudWatchAlarmWrapper]
