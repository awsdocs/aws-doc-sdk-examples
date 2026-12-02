# Systems Manager code examples for the SDK for Python (Boto3)

## Overview

Shows how to use the AWS SDK for Python (Boto3) to work with AWS Systems Manager.

<!--custom.overview.start-->
<!--custom.overview.end-->

_Systems Manager organizes, monitors, and automates management tasks on your AWS resources._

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

- [Hello Systems Manager](hello.py#L4) (`ListDocuments`)


### Basics

Code examples that show you how to perform the essential operations within a service.

- [Learn the basics](ssm_getting_started.py)


### Single actions

Code excerpts that show you how to call individual service functions.

- [CreateDocument](document.py#L32)
- [CreateMaintenanceWindow](maintenance_window.py#L32)
- [CreateOpsItem](ops_item.py#L34)
- [DeleteDocument](document.py#L59)
- [DeleteMaintenanceWindow](maintenance_window.py#L73)
- [DeleteOpsItem](ops_item.py#L73)
- [DescribeDocumentPermission](scenarios/ssm_document_sharing/ssm_wrapper.py#L165)
- [DescribeOpsItems](ops_item.py#L95)
- [ListCommandInvocations](document.py#L159)
- [ListDocuments](scenarios/ssm_document_sharing/ssm_wrapper.py#L200)
- [ModifyDocumentPermission](scenarios/ssm_document_sharing/ssm_wrapper.py#L118)
- [SendCommand](document.py#L82)
- [UpdateMaintenanceWindow](maintenance_window.py#L97)
- [UpdateOpsItem](ops_item.py#L126)

### Scenarios

Code examples that show you how to accomplish a specific task by calling multiple
functions within the same service.

- [Share documents with organizations](scenarios/ssm_document_sharing/scenario_share_ssm_documents.py)


<!--custom.examples.start-->
<!--custom.examples.end-->

## Run the examples

### Instructions


<!--custom.instructions.start-->
<!--custom.instructions.end-->

#### Hello Systems Manager

This example shows you how to get started using Systems Manager.

```
python hello.py
```

#### Learn the basics

This example shows you how to do the following:

- Create a maintenance window.
- Modify the maintenance window schedule.
- Create a document.
- Send a command to a specified EC2 instance.
- Create an OpsItem.
- Update and resolve the OpsItem.
- Delete the maintenance window, OpsItem, and document.

<!--custom.basic_prereqs.ssm_Scenario.start-->
<!--custom.basic_prereqs.ssm_Scenario.end-->

Start the example by running the following at a command prompt:

```
python ssm_getting_started.py
```


<!--custom.basics.ssm_Scenario.start-->
<!--custom.basics.ssm_Scenario.end-->


#### Share documents with organizations

This example shows you how to share documents with organizations and organizational units by using resource shares.

- Check that an organization exists, and create two organizational units to share with.
- Create a document to share.
- Share the document with an organization or organizational unit by using a resource share.
- Verify the resource share.
- Add a second organizational unit to the resource share.
- Compare sharing with a resource share to sharing with individual accounts, using a second document.
- List documents to confirm visibility.
- Clean up all resources in the correct dependency order.

<!--custom.scenario_prereqs.ssm_ShareDocuments_Scenario.start-->
This scenario requires an existing AWS Organization:

* An AWS account that is part of the organization. In the management account, the scenario can create two OUs and turn on RAM sharing with the organization. In a member account, you enter the ARNs of existing OUs.
* If the account has no organization, the scenario explains how to create one and ends without creating anything. Create the organization, then run the scenario again.
<!--custom.scenario_prereqs.ssm_ShareDocuments_Scenario.end-->

Start the example by running the following at a command prompt:

```
python scenarios/ssm_document_sharing/scenario_share_ssm_documents.py
```


<!--custom.scenarios.ssm_ShareDocuments_Scenario.start-->
<!--custom.scenarios.ssm_ShareDocuments_Scenario.end-->

### Tests

⚠ Running tests might result in charges to your AWS account.


To find instructions for running these tests, see the [README](../../README.md#Tests)
in the `python` folder.



<!--custom.tests.start-->
<!--custom.tests.end-->

## Additional resources

- [Systems Manager User Guide](https://docs.aws.amazon.com/systems-manager/latest/userguide/what-is-systems-manager.html)
- [Systems Manager API Reference](https://docs.aws.amazon.com/systems-manager/latest/APIReference/Welcome.html)
- [SDK for Python (Boto3) Systems Manager reference](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/ssm.html)

<!--custom.resources.start-->
<!--custom.resources.end-->

---

Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.

SPDX-License-Identifier: Apache-2.0
