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
from sns_cloudwatch_alarm_scenario import (
    AlarmVerificationError,
    CloudWatchAlarmNotificationScenario,
)
from sns_wrapper import SnsWrapper

TOPIC_ARN = "arn:aws:sns:us-east-1:123456789012:test-topic"
SUBSCRIPTION_ARN = "arn:aws:sns:us-east-1:123456789012:test-topic:sub-id"
ALARM_NAME = "test-alarm"
EMAIL = "user@example.com"
RUN_SUFFIX = "abc123def456"
TOPIC_NAME = f"alarm-notification-topic-{RUN_SUFFIX}"
RUN_ALARM_NAME = f"high-cpu-alarm-{RUN_SUFFIX}"
CONFIRMED = {"PendingConfirmation": "false"}
PENDING = {"PendingConfirmation": "true"}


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
def test_get_subscription_attributes(make_stubber, error_code):
    sns_stubber, _, sns_wrapper, _ = make_wrappers(make_stubber)
    sns_stubber.stub_get_subscription_attributes(
        SUBSCRIPTION_ARN, PENDING, error_code=error_code
    )

    if error_code is None:
        assert sns_wrapper.get_subscription_attributes(SUBSCRIPTION_ARN) == PENDING
    else:
        with pytest.raises(ClientError) as exc_info:
            sns_wrapper.get_subscription_attributes(SUBSCRIPTION_ARN)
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


def make_scenario(make_stubber, monkeypatch, **kwargs):
    """Make a scenario with a fixed run suffix that never really sleeps."""
    sns_stubber, cw_stubber, sns_wrapper, cw_wrapper = make_wrappers(make_stubber)
    kwargs.setdefault("sleep", lambda seconds: None)
    scenario = CloudWatchAlarmNotificationScenario(sns_wrapper, cw_wrapper, **kwargs)
    monkeypatch.setattr(scenario, "_new_run_suffix", lambda: RUN_SUFFIX)
    return scenario, sns_stubber, cw_stubber


def alarm_description(**overrides):
    alarm = {
        "AlarmName": RUN_ALARM_NAME,
        "StateValue": "OK",
        "ActionsEnabled": True,
        "AlarmActions": [TOPIC_ARN],
    }
    alarm.update(overrides)
    return alarm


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
        ("TestException", 6),
    ],
)
def test_scenario_run(
    make_stubber, stub_runner, monkeypatch, error_code, stop_on_index
):
    """
    Runs the whole scenario against stubs. When a call fails, the scenario
    stops and its cleanup runs for the resources created so far.
    """
    scenario, sns_stubber, cw_stubber = make_scenario(make_stubber, monkeypatch)

    with stub_runner(error_code, stop_on_index) as runner:
        runner.add(sns_stubber.stub_create_topic, TOPIC_NAME, TOPIC_ARN)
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
            RUN_ALARM_NAME,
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
            sns_stubber.stub_get_subscription_attributes, SUBSCRIPTION_ARN, CONFIRMED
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
            [RUN_ALARM_NAME],
            [alarm_description()],
        )

    # Cleanup runs in the scenario's `finally` block after the stubs above,
    # so its stubs are queued outside the stub runner. Each resource is deleted
    # only if this run started to create it:
    # - The alarm is tracked once `put_metric_alarm` (index 3) is called, even
    #   if that call fails, so it is deleted when `stop_on_index >= 3`. When an
    #   earlier call fails, no alarm delete is expected.
    # - `subscription_arn` is set only after `subscribe` (index 1) succeeds, so
    #   the unsubscribe is expected only when `stop_on_index >= 2`.
    # - The topic delete is expected once `create_topic` (index 0) succeeds, so
    #   `stop_on_index >= 1`.
    if stop_on_index is None or stop_on_index >= 3:
        cw_stubber.stub_delete_alarms_by_name([RUN_ALARM_NAME])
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


def test_early_failure_does_not_delete_alarm(make_stubber, monkeypatch, capsys):
    """If the first call fails, cleanup must not touch any alarm."""
    scenario, sns_stubber, cw_stubber = make_scenario(make_stubber, monkeypatch)
    sns_stubber.stub_create_topic(TOPIC_NAME, TOPIC_ARN, error_code="TestException")

    with pytest.raises(ClientError):
        scenario.run(EMAIL)

    assert scenario.alarm_name is None
    output = capsys.readouterr().out
    assert "Deleted CloudWatch alarm" not in output
    # A DeleteAlarms call would fail here, because no stub is queued for it.
    cw_stubber.assert_no_pending_responses()


@pytest.mark.parametrize(
    "alarms, reason",
    [
        ([], f"No alarm found with name '{RUN_ALARM_NAME}'."),
        (
            [alarm_description(AlarmName="someone-elses-alarm")],
            f"No alarm found with name '{RUN_ALARM_NAME}'.",
        ),
        ([alarm_description(ActionsEnabled=False)], "actions are disabled"),
        (
            [{"AlarmName": RUN_ALARM_NAME, "AlarmActions": [TOPIC_ARN]}],
            "actions are disabled",
        ),
        (
            [alarm_description(AlarmActions=[])],
            f"does not publish to this run's topic {TOPIC_ARN}",
        ),
        (
            [
                alarm_description(
                    AlarmActions=["arn:aws:sns:us-east-1:123456789012:other"]
                )
            ],
            f"does not publish to this run's topic {TOPIC_ARN}",
        ),
    ],
)
def test_verification_failures(make_stubber, monkeypatch, capsys, alarms, reason):
    """A misconfigured or missing alarm is reported as a failure, not success."""
    scenario, _, cw_stubber = make_scenario(make_stubber, monkeypatch)
    scenario.topic_arn = TOPIC_ARN
    scenario.alarm_name = RUN_ALARM_NAME
    cw_stubber.stub_describe_alarms([RUN_ALARM_NAME], alarms)

    with pytest.raises(AlarmVerificationError, match="."):
        scenario._step_describe_alarm()

    output = capsys.readouterr().out
    assert "Verification failed" in output
    assert reason in output
    assert "correctly configured" not in output


def test_verification_success(make_stubber, monkeypatch, capsys):
    scenario, _, cw_stubber = make_scenario(make_stubber, monkeypatch)
    scenario.topic_arn = TOPIC_ARN
    scenario.alarm_name = RUN_ALARM_NAME
    cw_stubber.stub_describe_alarms([RUN_ALARM_NAME], [alarm_description()])

    scenario._step_describe_alarm()

    output = capsys.readouterr().out
    assert "Actions enabled: True" in output
    assert f"Alarm actions: {TOPIC_ARN}" in output
    assert "correctly configured" in output
    assert "Verification failed" not in output


def queue_full_run(sns_stubber, cw_stubber, alarm, confirmed=True):
    """Queue the stubs for a whole run, including its cleanup."""
    sns_stubber.stub_create_topic(TOPIC_NAME, TOPIC_ARN)
    sns_stubber.stub_subscribe(
        TOPIC_ARN, "email", EMAIL, SUBSCRIPTION_ARN, return_arn=True
    )
    sns_stubber.stub_set_topic_attributes(TOPIC_ARN, "DisplayName", "CloudWatch Alarms")
    cw_stubber.stub_put_metric_alarm_with_actions(
        RUN_ALARM_NAME,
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
    sns_stubber.stub_get_subscription_attributes(
        SUBSCRIPTION_ARN, CONFIRMED if confirmed else PENDING
    )
    if confirmed:
        sns_stubber.stub_publish(ANY, "message-id", topic_arn=TOPIC_ARN, subject=ANY)
    cw_stubber.stub_describe_alarms([RUN_ALARM_NAME], [alarm])
    cw_stubber.stub_delete_alarms_by_name([RUN_ALARM_NAME])
    sns_stubber.stub_unsubscribe(SUBSCRIPTION_ARN)
    sns_stubber.stub_delete_topic(TOPIC_ARN)


def test_run_fails_and_cleans_up_when_actions_disabled(
    make_stubber, monkeypatch, capsys
):
    scenario, sns_stubber, cw_stubber = make_scenario(make_stubber, monkeypatch)
    queue_full_run(sns_stubber, cw_stubber, alarm_description(ActionsEnabled=False))

    with pytest.raises(AlarmVerificationError):
        scenario.run(EMAIL)

    output = capsys.readouterr().out
    assert "Verification failed: The alarm's actions are disabled." in output
    assert "correctly configured" not in output
    assert "All resources cleaned up successfully." in output


def test_run_skips_test_message_when_subscription_not_confirmed(
    make_stubber, monkeypatch, capsys
):
    scenario, sns_stubber, cw_stubber = make_scenario(
        make_stubber, monkeypatch, confirmation_timeout=5, poll_interval=5
    )
    # No publish stub is queued, so a Publish call would fail the test.
    queue_full_run(sns_stubber, cw_stubber, alarm_description(), confirmed=False)

    scenario.run(EMAIL)

    output = capsys.readouterr().out
    assert "Timed out. The subscription is still pending confirmation." in output
    assert "Skipped, because the subscription is not confirmed" in output
    assert "Published test message" not in output
    sns_stubber.assert_no_pending_responses()


def test_wait_for_confirmation_polls_until_confirmed(make_stubber, monkeypatch, capsys):
    sleeps = []
    scenario, sns_stubber, _ = make_scenario(
        make_stubber,
        monkeypatch,
        confirmation_timeout=30,
        poll_interval=5,
        sleep=sleeps.append,
    )
    scenario.subscription_arn = SUBSCRIPTION_ARN
    sns_stubber.stub_get_subscription_attributes(SUBSCRIPTION_ARN, PENDING)
    sns_stubber.stub_get_subscription_attributes(SUBSCRIPTION_ARN, PENDING)
    sns_stubber.stub_get_subscription_attributes(SUBSCRIPTION_ARN, CONFIRMED)

    assert scenario._step_wait_for_confirmation() is True

    assert sleeps == [5, 5]
    assert "The subscription is confirmed." in capsys.readouterr().out


def test_wait_for_confirmation_times_out(make_stubber, monkeypatch, capsys):
    sleeps = []
    scenario, sns_stubber, _ = make_scenario(
        make_stubber,
        monkeypatch,
        confirmation_timeout=10,
        poll_interval=5,
        sleep=sleeps.append,
    )
    scenario.subscription_arn = SUBSCRIPTION_ARN
    sns_stubber.stub_get_subscription_attributes(SUBSCRIPTION_ARN, PENDING)
    sns_stubber.stub_get_subscription_attributes(SUBSCRIPTION_ARN, PENDING)

    assert scenario._step_wait_for_confirmation() is False

    assert sleeps == [5]
    assert "Timed out" in capsys.readouterr().out


def test_wait_for_confirmation_can_be_skipped(make_stubber, monkeypatch, capsys):
    def interrupt(seconds):
        raise KeyboardInterrupt

    scenario, sns_stubber, _ = make_scenario(make_stubber, monkeypatch, sleep=interrupt)
    scenario.subscription_arn = SUBSCRIPTION_ARN
    sns_stubber.stub_get_subscription_attributes(SUBSCRIPTION_ARN, PENDING)

    assert scenario._step_wait_for_confirmation() is False

    assert "Skipped waiting for the confirmation." in capsys.readouterr().out


def test_test_message_says_it_came_from_sns(make_stubber, monkeypatch, capsys):
    scenario, sns_stubber, _ = make_scenario(make_stubber, monkeypatch)
    scenario.topic_arn = TOPIC_ARN
    sns_stubber.stub_publish(ANY, "message-id", topic_arn=TOPIC_ARN, subject=ANY)

    scenario._step_publish_test()

    output = capsys.readouterr().out
    assert "directly to the SNS topic" in output
    assert "The alarm itself has not fired." in output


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


class FakeAws:
    """In-memory SNS and CloudWatch state that two scenario runs can share."""

    def __init__(self):
        self.topics = {}
        self.alarms = {}
        self.deleted_alarms = []


class FakeSns:
    """Behaves like SnsWrapper, including CreateTopic reusing a topic name."""

    def __init__(self, aws, fail_create_topic=False, before_publish=None):
        self.aws = aws
        self.fail_create_topic = fail_create_topic
        self.before_publish = before_publish

    def create_topic(self, topic_name):
        if self.fail_create_topic:
            raise ClientError(
                {"Error": {"Code": "AuthorizationError", "Message": "denied"}},
                "CreateTopic",
            )
        arn = f"arn:aws:sns:us-east-1:123456789012:{topic_name}"
        self.aws.topics[topic_name] = arn
        return arn

    def subscribe(self, topic_arn, protocol, endpoint):
        return f"{topic_arn}:sub"

    def get_subscription_attributes(self, subscription_arn):
        return CONFIRMED

    def set_topic_attributes(self, topic_arn, attribute_name, attribute_value):
        pass

    def publish(self, topic_arn, message, subject=None):
        if self.before_publish is not None:
            hook, self.before_publish = self.before_publish, None
            hook()
        if topic_arn not in self.aws.topics.values():
            raise ClientError(
                {"Error": {"Code": "NotFound", "Message": "no topic"}}, "Publish"
            )
        return "message-id"

    def unsubscribe(self, subscription_arn):
        pass

    def delete_topic(self, topic_arn):
        for name, arn in list(self.aws.topics.items()):
            if arn == topic_arn:
                del self.aws.topics[name]


class FakeCloudWatch:
    def __init__(self, aws):
        self.aws = aws

    def put_metric_alarm(self, alarm_name, alarm_actions, actions_enabled, **kwargs):
        self.aws.alarms[alarm_name] = {
            "AlarmName": alarm_name,
            "AlarmActions": alarm_actions,
            "ActionsEnabled": actions_enabled,
        }

    def describe_alarms(self, alarm_names):
        return [self.aws.alarms[n] for n in alarm_names if n in self.aws.alarms]

    def delete_alarms(self, alarm_names):
        for name in alarm_names:
            self.aws.deleted_alarms.append(name)
            self.aws.alarms.pop(name, None)


def test_failed_start_of_other_run_does_not_delete_alarm(monkeypatch, capsys):
    """
    Run B fails on its first call while run A is in progress. Even if both runs
    were given the same names, B must not delete A's alarm.
    """
    aws = FakeAws()
    run_a = CloudWatchAlarmNotificationScenario(
        FakeSns(aws), FakeCloudWatch(aws), sleep=lambda s: None
    )
    run_b = CloudWatchAlarmNotificationScenario(
        FakeSns(aws, fail_create_topic=True), FakeCloudWatch(aws)
    )
    for run in (run_a, run_b):
        monkeypatch.setattr(run, "_new_run_suffix", lambda: RUN_SUFFIX)

    def start_run_b():
        with pytest.raises(ClientError):
            run_b.run(EMAIL)

    run_a.sns_wrapper.before_publish = start_run_b

    run_a.run(EMAIL)

    assert aws.deleted_alarms == [RUN_ALARM_NAME]  # Only run A's own cleanup.
    assert "No alarm found" not in capsys.readouterr().out


def test_overlapping_runs_use_separate_resources(capsys):
    """Two runs that overlap each get their own topic and alarm."""
    aws = FakeAws()
    run_a = CloudWatchAlarmNotificationScenario(
        FakeSns(aws), FakeCloudWatch(aws), sleep=lambda s: None
    )
    run_b = CloudWatchAlarmNotificationScenario(
        FakeSns(aws), FakeCloudWatch(aws), sleep=lambda s: None
    )
    seen = {}

    def run_b_to_completion():
        seen["a_topics"] = dict(aws.topics)
        run_b.run(EMAIL)
        seen["b_topic_arn"] = run_b.topic_arn

    run_a.sns_wrapper.before_publish = run_b_to_completion

    # Run A's Publish and its verification still succeed after run B has
    # created and cleaned up its own resources.
    run_a.run(EMAIL)

    assert len(seen["a_topics"]) == 1
    assert seen["b_topic_arn"] not in seen["a_topics"].values()
    assert len(aws.deleted_alarms) == 2 and len(set(aws.deleted_alarms)) == 2
    assert "Verification failed" not in capsys.readouterr().out
