# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

"""
Amazon CloudWatch Logs: Account-Level Retention Policies and Essentials Log Class Scenario

This scenario demonstrates:
1. Creating log groups using Standard and Essentials log classes.
2. Setting an individual log-group-level retention policy.
3. Using dry run to preview account-level retention policy impact.
4. Applying an account-level retention policy.
5. Verifying the policy and inspecting log group retention details.
6. Deleting the account-level retention policy with dry run preview.
7. Cleaning up all created resources.
"""

import json
import logging
import os
import sys

from botocore.exceptions import ClientError

from logs_wrapper import CloudWatchLogsWrapper

# Add the python folder to the path so demo_tools can be imported without setup.
sys.path.append(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..")
)
import demo_tools.question as q  # noqa: E402

logger = logging.getLogger(__name__)

# Constants for the scenario
STANDARD_LOG_GROUP = "sdk-example-standard-logs"
ESSENTIALS_LOG_GROUP = "sdk-example-essentials-logs"
LOG_STREAM_NAME = "sdk-example-stream"
POLICY_NAME = "sdk-example-retention-policy"
LOG_GROUP_PREFIX = "sdk-example-"


# snippet-start:[python.example_code.cloudwatch-logs.AccountRetentionScenario]
class AccountRetentionScenario:
    """Runs an interactive scenario demonstrating account-level retention policies."""

    def __init__(self, wrapper: CloudWatchLogsWrapper) -> None:
        """
        Initializes the scenario with a CloudWatch Logs wrapper.

        :param wrapper: An instance of CloudWatchLogsWrapper.
        """
        self.wrapper = wrapper
        self.policy_created = False

    def run_scenario(self) -> None:
        """Runs the full account-level retention policy scenario."""
        print("-" * 88)
        print(
            "Welcome to the Amazon CloudWatch Logs Account-Level Retention"
            " Policies and Essentials Log Class scenario."
        )
        print("-" * 88)
        print(
            "The scenario creates two log groups and one account-level policy, and"
            " deletes them before it finishes. If it is interrupted and cleanup does"
            " not run, delete these resources yourself:"
        )
        print(f"  Account policy: {POLICY_NAME} (type RETENTION_POLICY)")
        print(f"  Log groups: {STANDARD_LOG_GROUP}, {ESSENTIALS_LOG_GROUP}")

        try:
            self._setup()
            self._step_1_dry_run_put_policy()
            self._step_2_create_policy()
            self._step_3_verify_policy()
            self._step_4_inspect_log_groups()
            self._step_5_dry_run_delete_policy()
            self._step_6_delete_policy()
        finally:
            self._cleanup()

        print("-" * 88)
        print("Scenario complete. Thanks for watching!")
        print("-" * 88)

    def _setup(self) -> None:
        """Creates log groups, a log stream, sample log events, and a retention policy."""
        print("\n--- Setup ---")

        # 1. Create a Standard log group.
        print(f"\nCreating Standard log group '{STANDARD_LOG_GROUP}'...")
        self.wrapper.create_log_group(STANDARD_LOG_GROUP, "STANDARD")

        # 2. Create an Essentials log group.
        print(f"Creating Essentials log group '{ESSENTIALS_LOG_GROUP}'...")
        self.wrapper.create_log_group(ESSENTIALS_LOG_GROUP, "INFREQUENT_ACCESS")
        print(
            "  The Essentials (Infrequent Access) log class provides lower ingestion"
            " costs for logs that are accessed infrequently."
        )

        # 3. Create a log stream and put sample log events.
        print(f"\nCreating log stream '{LOG_STREAM_NAME}' in '{STANDARD_LOG_GROUP}'...")
        self.wrapper.create_log_stream(STANDARD_LOG_GROUP, LOG_STREAM_NAME)

        print("Putting sample log events...")
        sample_messages = [
            "Sample application log event 1",
            "Sample application log event 2",
            "Sample application log event 3",
        ]
        self.wrapper.put_log_events(
            STANDARD_LOG_GROUP, LOG_STREAM_NAME, sample_messages
        )

        # 4. Set a log-group-level retention policy on the Standard log group.
        print(f"\nSetting retention policy on '{STANDARD_LOG_GROUP}' to 365 days...")
        self.wrapper.put_retention_policy(STANDARD_LOG_GROUP, 365)

        # 5. Verify the log groups were created.
        print("\nVerifying log groups...")
        log_groups = self.wrapper.describe_log_groups(
            log_group_name_prefix=LOG_GROUP_PREFIX
        )
        for lg in log_groups:
            print(
                f"  Log group: {lg['logGroupName']}, "
                f"Class: {lg.get('logGroupClass', 'STANDARD')}, "
                f"Retention: {lg.get('retentionInDays', 'Never expire')}"
            )

        q.ask("\nPress Enter to continue to Step 1...")

    def _step_1_dry_run_put_policy(self) -> None:
        """Previews account-level retention policy impact with a dry run."""
        print("\n--- Step 1: Preview Account-Level Retention Policy (Dry Run) ---")
        print(
            f"Performing a dry run of PutAccountPolicy with 90-day RETROACTIVE"
            f" retention scoped to '{LOG_GROUP_PREFIX}'..."
        )

        policy_document = json.dumps(
            {"retentionInDays": 90, "enforcementMode": "RETROACTIVE"}
        )
        response = self.wrapper.put_account_policy(
            policy_name=POLICY_NAME,
            policy_document=policy_document,
            policy_type="RETENTION_POLICY",
            selection_criteria=f'LogGroupNamePrefix="{LOG_GROUP_PREFIX}"',
            dry_run=True,
        )

        dry_run_result = response.get("dryRunResult", dict())
        self._print_dry_run_result(dry_run_result)

        q.ask("\nPress Enter to continue to Step 2...")

    def _step_2_create_policy(self) -> None:
        """Creates the account-level retention policy."""
        print("\n--- Step 2: Create the Account-Level Retention Policy ---")
        print(f"Creating policy '{POLICY_NAME}' with 90-day RETROACTIVE retention...")

        policy_document = json.dumps(
            {"retentionInDays": 90, "enforcementMode": "RETROACTIVE"}
        )
        response = self.wrapper.put_account_policy(
            policy_name=POLICY_NAME,
            policy_document=policy_document,
            policy_type="RETENTION_POLICY",
            selection_criteria=f'LogGroupNamePrefix="{LOG_GROUP_PREFIX}"',
            dry_run=False,
        )

        policy = response.get("accountPolicy", dict())
        print(f"  Policy Name: {policy.get('policyName')}")
        print(f"  Policy Type: {policy.get('policyType')}")
        print(f"  Policy Document: {policy.get('policyDocument')}")
        print(f"  Selection Criteria: {policy.get('selectionCriteria')}")
        self.policy_created = True

        print(
            "\nAn account-level policy can take up to 24 hours to apply to log groups,"
            " so retention does not change during this scenario. Use the dry run to"
            " preview the impact of a policy."
        )
        print(
            "Warning: a policy that is shorter than a log group's own retention"
            " deletes the older log events. The log groups in this scenario are"
            " empty, so no data is lost."
        )

        q.ask("\nPress Enter to continue to Step 3...")

    def _step_3_verify_policy(self) -> None:
        """Verifies the account-level retention policy was created."""
        print("\n--- Step 3: Verify the Account-Level Retention Policy ---")
        print("Describing account retention policies...")

        policies = self.wrapper.describe_account_policies(
            policy_type="RETENTION_POLICY",
            policy_name=POLICY_NAME,
        )

        if policies:
            for policy in policies:
                print(f"  Policy Name: {policy.get('policyName')}")
                print(f"  Policy Document: {policy.get('policyDocument')}")
                print(f"  Selection Criteria: {policy.get('selectionCriteria')}")
        else:
            print("  No retention policies found.")

        q.ask("\nPress Enter to continue to Step 4...")

    def _step_4_inspect_log_groups(self) -> None:
        """Inspects the retention reported for each log group."""
        print("\n--- Step 4: Inspect Log Group Retention Details ---")
        print("Describing log groups...")

        log_groups = self.wrapper.describe_log_groups(
            log_group_name_prefix=LOG_GROUP_PREFIX
        )

        print(
            f"\n{'Log Group Name':<40} {'Class':<20} {'Retention (days)':<18}"
            f" {'Retention Policy':<30}"
        )
        print("-" * 110)
        for lg in log_groups:
            name = lg.get("logGroupName", "N/A")
            lg_class = lg.get("logGroupClass", "STANDARD")
            retention = lg.get("retentionInDays", "Never expire")
            policy_name = lg.get("retentionPolicyName", "-")
            print(f"  {name:<38} {lg_class:<20} {retention:<18} {policy_name:<30}")

        print(
            "\nThe Retention Policy column shows the account-level policy that applies"
            " to a log group. It stays empty until the policy takes effect, which can"
            " take up to 24 hours."
        )

        q.ask("\nPress Enter to continue to Step 5...")

    def _step_5_dry_run_delete_policy(self) -> None:
        """Previews the impact of deleting the retention policy with a dry run."""
        print(
            "\n--- Step 5: Preview Deletion of Account-Level Retention Policy"
            " (Dry Run) ---"
        )
        print(f"Performing a dry run of DeleteAccountPolicy for '{POLICY_NAME}'...")

        response = self.wrapper.delete_account_policy(
            policy_name=POLICY_NAME,
            policy_type="RETENTION_POLICY",
            dry_run=True,
        )

        dry_run_result = response.get("dryRunResult", dict())
        self._print_dry_run_result(dry_run_result)

        q.ask("\nPress Enter to continue to Step 6...")

    def _step_6_delete_policy(self) -> None:
        """Deletes the account-level retention policy."""
        print("\n--- Step 6: Delete the Account-Level Retention Policy ---")
        print(f"Deleting account policy '{POLICY_NAME}'...")

        self.wrapper.delete_account_policy(
            policy_name=POLICY_NAME,
            policy_type="RETENTION_POLICY",
            dry_run=False,
        )
        self.policy_created = False
        print(
            "  The policy was deleted before it took effect, so it did not change"
            " the retention of any log group."
        )

        # Confirm the policy was deleted.
        print("Verifying the policy was deleted...")
        try:
            policies = self.wrapper.describe_account_policies(
                policy_type="RETENTION_POLICY",
                policy_name=POLICY_NAME,
            )
            if not policies:
                print("  Confirmed: Policy has been deleted.")
            else:
                print(f"  Warning: {len(policies)} policy(ies) still found.")
        except ClientError as error:
            if error.response["Error"]["Code"] == "ResourceNotFoundException":
                print("  Confirmed: Policy has been deleted.")
            else:
                raise

    def _cleanup(self) -> None:
        """Removes all resources created during the scenario."""
        print("\n--- Cleanup ---")

        # Delete the account policy if the scenario stopped before removing it.
        if self.policy_created:
            try:
                self.wrapper.delete_account_policy(
                    policy_name=POLICY_NAME,
                    policy_type="RETENTION_POLICY",
                )
                self.policy_created = False
            except ClientError as error:
                if error.response["Error"]["Code"] != "ResourceNotFoundException":
                    # Log and continue so the log groups are still deleted.
                    logger.warning("Could not delete account policy: %s", error)

        # Delete both log groups.
        for lg_name in [STANDARD_LOG_GROUP, ESSENTIALS_LOG_GROUP]:
            print(f"Deleting log group '{lg_name}'...")
            try:
                self.wrapper.delete_log_group(lg_name)
            except ClientError as error:
                # Log and continue so every log group gets a delete attempt.
                logger.warning("Could not delete log group '%s': %s", lg_name, error)

        # Verify cleanup.
        try:
            log_groups = self.wrapper.describe_log_groups(
                log_group_name_prefix=LOG_GROUP_PREFIX
            )
        except ClientError as error:
            logger.warning("Could not verify cleanup: %s", error)
            return
        remaining = [
            lg["logGroupName"]
            for lg in log_groups
            if lg["logGroupName"] in [STANDARD_LOG_GROUP, ESSENTIALS_LOG_GROUP]
        ]
        if not remaining:
            print("  All demo log groups have been cleaned up.")
        else:
            print(f"  Warning: These log groups still exist: {remaining}")

    @staticmethod
    def _print_dry_run_result(result: dict) -> None:
        """Prints the dry run result in a human-readable format."""
        print(f"  Total matched log groups: {result.get('totalMatchedLogGroups', 0)}")
        print(
            f"  Increased retention count: "
            f"{result.get('increasedRetentionLogGroupCount', 0)}"
        )
        print(
            f"  Decreased retention count: "
            f"{result.get('decreasedRetentionLogGroupCount', 0)}"
        )
        print(
            f"  Unchanged retention count: "
            f"{result.get('unchangedRetentionLogGroupCount', 0)}"
        )
        print(f"  Failed analysis count: {result.get('failedAnalysisCount', 0)}")

        top_impacted = result.get("topLogGroupsImpacted", list())
        if top_impacted:
            print("\n  Top log groups impacted:")
            for lg_impact in top_impacted:
                print(
                    f"    - {lg_impact.get('logGroupName')}: "
                    f"current={lg_impact.get('currentRetention')}, "
                    f"proposed={lg_impact.get('proposedRetention')}, "
                    f"stored_bytes={lg_impact.get('storedBytes', 0)}"
                )


# snippet-end:[python.example_code.cloudwatch-logs.AccountRetentionScenario]


def main() -> None:
    """Entry point for the scenario."""
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    wrapper = CloudWatchLogsWrapper.from_client()
    scenario = AccountRetentionScenario(wrapper)
    scenario.run_scenario()


if __name__ == "__main__":
    main()
