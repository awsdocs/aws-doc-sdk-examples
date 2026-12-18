# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

"""
Unit tests for the SNS CloudWatch alarm notification scenario. All AWS calls
are stubbed with the botocore Stubber, so no AWS credentials are needed.
"""

import boto3
import pytest
from botocore.exceptions import ClientError
from botocore.stub import ANY

from cloudwatch_wrapper import CloudWatchWrapper
from sns_cloudwatch_alarm_scenario import CloudWatchAlarmNotificationScenario
from sns_wrapper import SnsWrapper

TOPIC_ARN = "arn:aws:sns:us-east-1:123456789012:test-topic"
SUBSCRIPTION_ARN = "arn:aws:sns:us-east-1:123456789012:test-topic:sub-id"
ALARM_NAME = "test-alarm"
EMAIL = "user@example.com"


def make_wrappers(make_stubber):
    sns_client = boto3.client("sns")
    cw_client = boto3.client("cloudwatch")
    return (
        make_stubber(sns_client),
        make_stubber(cw_client),
        SnsWrapper(sns_client),
        CloudWatchWrapper(cw_client),
    )


@pytest.mark.parametrize("error_code", [None, "TestException"])
def test_create_topic(make_stubber, error_code):
    sns_stubber, _, sns_wrapper, _ = make_wrappers(make_stubber)
    sns_stubber.stub_create_topic("test-topic", TOPIC_ARN, error_code=error_code)

    if error_code is None:
        assert sns_wrapper.create_topic("test-topic") == TOPIC_ARN
    else:
        with pytest.raises(ClientError) as exc_info:
            sns_wrapper.create_topic("test-topic")
        assert exc_info.value.response["Error"]["Code"] == error_code


@pytest.mark.parametrize("error_code", [None, "TestException"])
def test_subscribe(make_stubber, error_code):
    sns_stubber, _, sns_wrapper, _ = make_wrappers(make_stubber)
    sns_stubber.stub_subscribe(
        TOPIC_ARN,
        "email",
        EMAIL,
        SUBSCRIPTION_ARN,
        return_arn=True,
        error_code=error_code,
    )

    if error_code is None:
        assert sns_wrapper.subscribe(TOPIC_ARN, "email", EMAIL) == SUBSCRIPTION_ARN
    else:
        with pytest.raises(ClientError) as exc_info:
            sns_wrapper.subscribe(TOPIC_ARN, "email", EMAIL)
        assert exc_info.value.response["Error"]["Code"] == error_code


@pytest.mark.parametrize("error_code", [None, "TestException"])
def test_set_topic_attributes(make_stubber, error_code):
    sns_stubber, _, sns_wrapper, _ = make_wrappers(make_stubber)
    sns_stubber.stub_set_topic_attributes(
        TOPIC_ARN, "DisplayName", "Alarms", error_code=error_code
    )

    if error_code is None:
        sns_wrapper.set_topic_attributes(TOPIC_ARN, "DisplayName", "Alarms")
    else:
        with pytest.raises(ClientError) as exc_info:
            sns_wrapper.set_topic_attributes(TOPIC_ARN, "DisplayName", "Alarms")
        assert exc_info.value.response["Error"]["Code"] == error_code


@pytest.mark.parametrize("subject", [None, "Test subject"])
@pytest.mark.parametrize("error_code", [None, "TestException"])
def test_publish(make_stubber, error_code, subject):
    sns_stubber, _, sns_wrapper, _ = make_wrappers(make_stubber)
    sns_stubber.stub_publish(
        "hello",
        "message-id",
        topic_arn=TOPIC_ARN,
        subject=subject,
        error_code=error_code,
    )

    if error_code is None:
        assert sns_wrapper.publish(TOPIC_ARN, "hello", subject) == "message-id"
    else:
        with pytest.raises(ClientError) as exc_info:
            sns_wrapper.publish(TOPIC_ARN, "hello", subject)
        assert exc_info.value.response["Error"]["Code"] == error_code


@pytest.mark.parametrize("error_code", [None, "TestException"])
def test_unsubscribe(make_stubber, error_code):
    sns_stubber, _, sns_wrapper, _ = make_wrappers(make_stubber)
    sns_stubber.stub_unsubscribe(SUBSCRIPTION_ARN, error_code=error_code)

    if error_code is None:
        sns_wrapper.unsubscribe(SUBSCRIPTION_ARN)
    else:
        with pytest.raises(ClientError) as exc_info:
            sns_wrapper.unsubscribe(SUBSCRIPTION_ARN)
        assert exc_info.value.response["Error"]["Code"] == error_code


@pytest.mark.parametrize("error_code", [None, "TestException"])
def test_delete_topic(make_stubber, error_code):
    sns_stubber, _, sns_wrapper, _ = make_wrappers(make_stubber)
    sns_stubber.stub_delete_topic(TOPIC_ARN, error_code=error_code)

    if error_code is None:
        sns_wrapper.delete_topic(TOPIC_ARN)
    else:
        with pytest.raises(ClientError) as exc_info:
            sns_wrapper.delete_topic(TOPIC_ARN)
        assert exc_info.value.response["Error"]["Code"] == error_code


@pytest.mark.parametrize("error_code", [None, "TestException"])
def test_put_metric_alarm(make_stubber, error_code):
    _, cw_stubber, _, cw_wrapper = make_wrappers(make_stubber)
    params = {
        "alarm_name": ALARM_NAME,
        "alarm_description": "CPU high",
        "metric_name": "CPUUtilization",
        "namespace": "AWS/EC2",
        "statistic": "Average",
        "period": 300,
        "evaluation_periods": 1,
        "threshold": 70.0,
        "comparison_operator": "GreaterThanThreshold",
        "alarm_actions": [TOPIC_ARN],
    }
    cw_stubber.stub_put_metric_alarm_with_actions(**params, error_code=error_code)

    if error_code is None:
        cw_wrapper.put_metric_alarm(**params)
    else:
        with pytest.raises(ClientError) as exc_info:
            cw_wrapper.put_metric_alarm(**params)
        assert exc_info.value.response["Error"]["Code"] == error_code


@pytest.mark.parametrize("error_code", [None, "TestException"])
def test_describe_alarms(make_stubber, error_code):
    _, cw_stubber, _, cw_wrapper = make_wrappers(make_stubber)
    alarms = [{"AlarmName": ALARM_NAME, "StateValue": "INSUFFICIENT_DATA"}]
    cw_stubber.stub_describe_alarms([ALARM_NAME], alarms, error_code=error_code)

    if error_code is None:
        got = cw_wrapper.describe_alarms([ALARM_NAME])
        assert [a["AlarmName"] for a in got] == [ALARM_NAME]
    else:
        with pytest.raises(ClientError) as exc_info:
            cw_wrapper.describe_alarms([ALARM_NAME])
        assert exc_info.value.response["Error"]["Code"] == error_code


@pytest.mark.parametrize("error_code", [None, "TestException"])
def test_delete_alarms(make_stubber, error_code):
    _, cw_stubber, _, cw_wrapper = make_wrappers(make_stubber)
    cw_stubber.stub_delete_alarms_by_name([ALARM_NAME], error_code=error_code)

    if error_code is None:
        cw_wrapper.delete_alarms([ALARM_NAME])
    else:
        with pytest.raises(ClientError) as exc_info:
            cw_wrapper.delete_alarms([ALARM_NAME])
        assert exc_info.value.response["Error"]["Code"] == error_code


@pytest.mark.parametrize(
    "error_code, stop_on_index",
    [
        (None, None),
        ("TestException", 0),
        ("TestException", 1),
        ("TestException", 2),
        ("TestException", 3),
        ("TestException", 4),
        ("TestException", 5),
    ],
)
def test_scenario_run(make_stubber, stub_runner, error_code, stop_on_index):
    """
    Runs the whole scenario against stubs. When a call fails, the scenario
    stops and its cleanup runs for the resources created so far.
    """
    sns_stubber, cw_stubber, sns_wrapper, cw_wrapper = make_wrappers(make_stubber)
    scenario = CloudWatchAlarmNotificationScenario(sns_wrapper, cw_wrapper)

    with stub_runner(error_code, stop_on_index) as runner:
        runner.add(sns_stubber.stub_create_topic, ANY, TOPIC_ARN)
        runner.add(
            sns_stubber.stub_subscribe,
            TOPIC_ARN,
            "email",
            EMAIL,
            SUBSCRIPTION_ARN,
            return_arn=True,
        )
        runner.add(
            sns_stubber.stub_set_topic_attributes,
            TOPIC_ARN,
            "DisplayName",
            "CloudWatch Alarms",
        )
        runner.add(
            cw_stubber.stub_put_metric_alarm_with_actions,
            ANY,
            "Alarm when CPU exceeds 70 percent",
            "CPUUtilization",
            "AWS/EC2",
            "Average",
            300,
            1,
            70.0,
            "GreaterThanThreshold",
            [TOPIC_ARN],
        )
        runner.add(
            sns_stubber.stub_publish,
            ANY,
            "message-id",
            topic_arn=TOPIC_ARN,
            subject=ANY,
        )
        runner.add(
            cw_stubber.stub_describe_alarms,
            [ANY],
            [
                {
                    "AlarmName": ALARM_NAME,
                    "StateValue": "OK",
                    "AlarmActions": [TOPIC_ARN],
                }
            ],
        )

    # Cleanup runs in the scenario's `finally` block after the stubs above,
    # so its stubs are queued outside the stub runner. The alarm delete is
    # always expected, because `run()` sets `alarm_name` before any AWS call,
    # even when `create_topic` fails (stop_on_index=0). The topic delete is
    # expected once `create_topic` (index 0) succeeds, so `stop_on_index >= 1`.
    # `subscription_arn` is set only after `subscribe` (index 1) succeeds, so
    # the unsubscribe is expected only when `stop_on_index >= 2`.
    cw_stubber.stub_delete_alarms_by_name([ANY])
    if stop_on_index is None or stop_on_index >= 2:
        sns_stubber.stub_unsubscribe(SUBSCRIPTION_ARN)
    if stop_on_index is None or stop_on_index >= 1:
        sns_stubber.stub_delete_topic(TOPIC_ARN)

    if error_code is None:
        scenario.run(EMAIL)
    else:
        with pytest.raises(ClientError) as exc_info:
            scenario.run(EMAIL)
        assert exc_info.value.response["Error"]["Code"] == error_code


def test_cleanup_reports_failures(make_stubber, capsys):
    """A failed cleanup step must not be reported as a successful cleanup."""
    sns_stubber, cw_stubber, sns_wrapper, cw_wrapper = make_wrappers(make_stubber)
    scenario = CloudWatchAlarmNotificationScenario(sns_wrapper, cw_wrapper)
    scenario.alarm_name = ALARM_NAME
    scenario.topic_arn = TOPIC_ARN

    cw_stubber.stub_delete_alarms_by_name([ALARM_NAME], error_code="TestException")
    sns_stubber.stub_delete_topic(TOPIC_ARN)

    scenario._cleanup()

    output = capsys.readouterr().out
    assert "cleaned up successfully" not in output
    assert "Cleanup finished with 1 error(s)" in output
