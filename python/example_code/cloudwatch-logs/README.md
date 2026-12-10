# CloudWatch Logs code examples for the SDK for Python (Boto3)

## Overview

Shows how to use the AWS SDK for Python (Boto3) to work with Amazon CloudWatch Logs.

<!--custom.overview.start-->
<!--custom.overview.end-->

_CloudWatch Logs monitor, store, and access your log files from Amazon Elastic Compute Cloud instances, AWS CloudTrail, or other sources._

## ⚠ Important

* Running this code might result in charges to your AWS account. For more details, see [AWS Pricing](https://aws.amazon.com/pricing/) and [Free Tier](https://aws.amazon.com/free/).
* Running the tests might result in charges to your AWS account.
* We recommend that you grant your code least privilege. At most, grant only the minimum permissions required to perform the task. For more information, see [Grant least privilege](https://docs.aws.amazon.com/IAM/latest/UserGuide/best-practices.html#grant-least-privilege).
* This code is not tested in every AWS Region. For more information, see [AWS Regional Services](https://aws.amazon.com/about-aws/global-infrastructure/regional-product-services).

<!--custom.important.start-->
<!--custom.important.end-->

## Code examples

### Prerequisites

For prerequisites, see the [README](../../README.md#Prerequisites) in the `python` folder.

Install the packages required by these examples by running the following in a virtual environment:

```
python -m pip install -r requirements.txt
```

<!--custom.prerequisites.start-->
<!--custom.prerequisites.end-->

### Get started

- [Hello CloudWatch Logs](scenarios/syslog_ingestion/hello_cloudwatch_logs.py#L18) (`DescribeLogGroups`)


### Single actions

Code excerpts that show you how to call individual service functions.

- [CreateLogGroup](scenarios/account_retention_essentials_log_class/logs_wrapper.py#L44)
- [CreateLogStream](scenarios/account_retention_essentials_log_class/logs_wrapper.py#L77)
- [DeleteAccountPolicy](scenarios/account_retention_essentials_log_class/logs_wrapper.py#L308)
- [DeleteLogGroup](scenarios/account_retention_essentials_log_class/logs_wrapper.py#L354)
- [DeleteSyslogConfiguration](scenarios/syslog_ingestion/cloudwatch_logs_wrapper.py#L201)
- [DescribeAccountPolicies](scenarios/account_retention_essentials_log_class/logs_wrapper.py#L270)
- [DescribeLogGroups](scenarios/account_retention_essentials_log_class/logs_wrapper.py#L194)
- [GetQueryResults](scenarios/large-query/cloudwatch_query.py#L204)
- [ListSyslogConfigurations](scenarios/syslog_ingestion/cloudwatch_logs_wrapper.py#L151)
- [PutAccountPolicy](scenarios/account_retention_essentials_log_class/logs_wrapper.py#L225)
- [PutLogEvents](scenarios/account_retention_essentials_log_class/logs_wrapper.py#L113)
- [PutResourcePolicy](scenarios/syslog_ingestion/cloudwatch_logs_wrapper.py#L269)
- [PutRetentionPolicy](scenarios/account_retention_essentials_log_class/logs_wrapper.py#L155)
- [PutSyslogConfiguration](scenarios/syslog_ingestion/cloudwatch_logs_wrapper.py#L112)
- [StartQuery](scenarios/large-query/cloudwatch_query.py#L130)

### Scenarios

Code examples that show you how to accomplish a specific task by calling multiple
functions within the same service.

- [Account-level retention and Essentials log class scenario](scenarios/account_retention_essentials_log_class/logs_scenario.py)
- [Learn syslog ingestion basics](scenarios/syslog_ingestion/syslog_ingestion_scenario.py)
- [Run a large query](scenarios/large-query/exec.py)
- [Use scheduled events to invoke a Lambda function](../../example_code/lambda)


<!--custom.examples.start-->
<!--custom.examples.end-->

## Run the examples

### Instructions


<!--custom.instructions.start-->
<!--custom.instructions.end-->

#### Hello CloudWatch Logs

This example shows you how to get started using CloudWatch Logs.

```
python scenarios/syslog_ingestion/hello_cloudwatch_logs.py
```


#### Account-level retention and Essentials log class scenario

This example shows you how to do the following:

- Create log groups using Standard and Essentials log classes.
- Set a log-group-level retention policy.
- Use dry run to preview account-level retention policy impact.
- Apply and verify an account-level retention policy.
- Preview and delete the account-level retention policy.
- Clean up all created resources.

<!--custom.scenario_prereqs.cloudwatch-logs_Scenario_AccountRetention.start-->
<!--custom.scenario_prereqs.cloudwatch-logs_Scenario_AccountRetention.end-->

Start the example by running the following at a command prompt:

```
python scenarios/account_retention_essentials_log_class/logs_scenario.py
```


<!--custom.scenarios.cloudwatch-logs_Scenario_AccountRetention.start-->
<!--custom.scenarios.cloudwatch-logs_Scenario_AccountRetention.end-->

#### Learn syslog ingestion basics

This example shows you how to do the following:

- Deploy a CloudFormation stack that provisions a syslog VPC endpoint.
- Create a log group and add a resource policy for the syslog service.
- Create a syslog configuration with PutSyslogConfiguration.
- List syslog configurations with and without filters.
- Clean up by deleting the syslog configuration, log group, and stack.

<!--custom.scenario_prereqs.cloudwatch-logs_Scenario_SyslogIngestion.start-->
<!--custom.scenario_prereqs.cloudwatch-logs_Scenario_SyslogIngestion.end-->

Start the example by running the following at a command prompt:

```
python scenarios/syslog_ingestion/syslog_ingestion_scenario.py
```


<!--custom.scenarios.cloudwatch-logs_Scenario_SyslogIngestion.start-->
<!--custom.scenarios.cloudwatch-logs_Scenario_SyslogIngestion.end-->

#### Run a large query

This example shows you how to use CloudWatch Logs to query more than 10,000 records.


<!--custom.scenario_prereqs.cloudwatch-logs_Scenario_BigQuery.start-->
<!--custom.scenario_prereqs.cloudwatch-logs_Scenario_BigQuery.end-->

Start the example by running the following at a command prompt:

```
python scenarios/large-query/exec.py
```


<!--custom.scenarios.cloudwatch-logs_Scenario_BigQuery.start-->
<!--custom.scenarios.cloudwatch-logs_Scenario_BigQuery.end-->

#### Use scheduled events to invoke a Lambda function

This example shows you how to create an AWS Lambda function invoked by an Amazon EventBridge scheduled event.


<!--custom.scenario_prereqs.cross_LambdaScheduledEvents.start-->
<!--custom.scenario_prereqs.cross_LambdaScheduledEvents.end-->


<!--custom.scenarios.cross_LambdaScheduledEvents.start-->
<!--custom.scenarios.cross_LambdaScheduledEvents.end-->

### Tests

⚠ Running tests might result in charges to your AWS account.


To find instructions for running these tests, see the [README](../../README.md#Tests)
in the `python` folder.



<!--custom.tests.start-->
<!--custom.tests.end-->

## Additional resources

- [CloudWatch Logs User Guide](https://docs.aws.amazon.com/AmazonCloudWatch/latest/logs/WhatIsCloudWatchLogs.html)
- [CloudWatch Logs API Reference](https://docs.aws.amazon.com/AmazonCloudWatchLogs/latest/APIReference/Welcome.html)
- [SDK for Python (Boto3) CloudWatch Logs reference](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatch-logs.html)

<!--custom.resources.start-->
<!--custom.resources.end-->

---

Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.

SPDX-License-Identifier: Apache-2.0
