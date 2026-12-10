# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

"""
Stub functions that are used by the Amazon CloudWatch Logs unit tests.

When tests are run against an actual AWS account, the stubber class does not
set up stubs and passes all calls through to the Boto3 client.
"""

from botocore.stub import ANY

from test_tools.example_stubber import ExampleStubber


class CloudWatchLogsStubber(ExampleStubber):
    """
    A class that implements a variety of stub functions that are used by the
    CloudWatch Logs unit tests.

    The stubbed functions all expect certain parameters to be passed to them as
    part of the tests, and will raise errors when the actual parameters differ from
    the expected.
    """

    def __init__(self, client, use_stubs=True):
        """
        Initializes the object with a specific client and configures it for
        stubbing or AWS passthrough.

        :param client: A Boto3 CloudWatch Logs client.
        :param use_stubs: When True, use stubs to intercept requests. Otherwise,
                          pass requests through to AWS.
        """
        super().__init__(client, use_stubs)

    def stub_create_log_group(
        self, log_group_name, log_group_class=None, error_code=None
    ):
        expected_params = {"logGroupName": log_group_name}
        if log_group_class is not None:
            expected_params["logGroupClass"] = log_group_class
        self._stub_bifurcator(
            "create_log_group", expected_params, error_code=error_code
        )

    def stub_create_log_stream(self, log_group_name, log_stream_name, error_code=None):
        expected_params = {
            "logGroupName": log_group_name,
            "logStreamName": log_stream_name,
        }
        self._stub_bifurcator(
            "create_log_stream", expected_params, error_code=error_code
        )

    def stub_put_log_events(
        self, log_group_name, log_stream_name, next_sequence_token=None, error_code=None
    ):
        # The event timestamps are generated at call time, so any events match.
        expected_params = {
            "logGroupName": log_group_name,
            "logStreamName": log_stream_name,
            "logEvents": ANY,
        }
        response = {}
        if next_sequence_token is not None:
            response["nextSequenceToken"] = next_sequence_token
        self._stub_bifurcator(
            "put_log_events", expected_params, response, error_code=error_code
        )

    def stub_put_retention_policy(
        self, log_group_name, retention_in_days, error_code=None
    ):
        expected_params = {
            "logGroupName": log_group_name,
            "retentionInDays": retention_in_days,
        }
        self._stub_bifurcator(
            "put_retention_policy", expected_params, error_code=error_code
        )

    def stub_describe_log_groups(
        self, log_group_name_prefix=None, log_groups=None, error_code=None
    ):
        expected_params = {}
        if log_group_name_prefix is not None:
            expected_params["logGroupNamePrefix"] = log_group_name_prefix
        response = {"logGroups": log_groups if log_groups is not None else []}
        self._stub_bifurcator(
            "describe_log_groups", expected_params, response, error_code=error_code
        )

    def stub_put_account_policy(
        self,
        policy_name,
        policy_document,
        policy_type,
        selection_criteria=None,
        dry_run=False,
        response=None,
        error_code=None,
    ):
        expected_params = {
            "policyName": policy_name,
            "policyDocument": policy_document,
            "policyType": policy_type,
            "dryRun": dry_run,
        }
        if selection_criteria is not None:
            expected_params["selectionCriteria"] = selection_criteria
        self._stub_bifurcator(
            "put_account_policy", expected_params, response, error_code=error_code
        )

    def stub_describe_account_policies(
        self, policy_type, policy_name=None, account_policies=None, error_code=None
    ):
        expected_params = {"policyType": policy_type}
        if policy_name is not None:
            expected_params["policyName"] = policy_name
        response = {
            "accountPolicies": account_policies if account_policies is not None else []
        }
        self._stub_bifurcator(
            "describe_account_policies",
            expected_params,
            response,
            error_code=error_code,
        )

    def stub_delete_account_policy(
        self, policy_name, policy_type, dry_run=False, response=None, error_code=None
    ):
        expected_params = {
            "policyName": policy_name,
            "policyType": policy_type,
            "dryRun": dry_run,
        }
        self._stub_bifurcator(
            "delete_account_policy", expected_params, response, error_code=error_code
        )

    def stub_delete_log_group(self, log_group_name, error_code=None):
        self._stub_bifurcator(
            "delete_log_group", {"logGroupName": log_group_name}, error_code=error_code
        )
