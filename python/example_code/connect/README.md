# Amazon Connect code examples for the SDK for Python (Boto3)

## Overview

Shows how to use the AWS SDK for Python (Boto3) to work with Amazon Connect.

<!--custom.overview.start-->
<!--custom.overview.end-->

_Amazon Connect _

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
The `requirements.txt` file is in the `cases_on_contact_scenario` folder, so run the
install command from that folder.
<!--custom.prerequisites.end-->

### Get started

- [Hello Amazon Connect](cases_on_contact_scenario/connect_hello.py#L17) (`ListInstances`)


### Single actions

Code excerpts that show you how to call individual service functions.

- [DescribeContact](cases_on_contact_scenario/connect_wrapper.py#L66)
- [ListInstances](cases_on_contact_scenario/connect_wrapper.py#L41)
- [SearchContacts](cases_on_contact_scenario/connect_wrapper.py#L96)

### Scenarios

Code examples that show you how to accomplish a specific task by calling multiple
functions within the same service.

- [Cases on Contact scenario](cases_on_contact_scenario/cases_on_contact_scenario.py)


<!--custom.examples.start-->
<!--custom.examples.end-->

## Run the examples

### Instructions


<!--custom.instructions.start-->
<!--custom.instructions.end-->

#### Hello Amazon Connect

This example shows you how to get started using Amazon Connect.

```
python cases_on_contact_scenario/connect_hello.py
```


#### Cases on Contact scenario

This example shows you how to do the following:

- List Amazon Connect instances and select an active instance.
- Search for recent contacts in a time range using SearchContacts.
- Describe a contact using DescribeContact and inspect the Cases field.
- Display case IDs and reference numbers associated with the contact.

<!--custom.scenario_prereqs.connect_Scenario_CasesOnContact.start-->
<!--custom.scenario_prereqs.connect_Scenario_CasesOnContact.end-->

Start the example by running the following at a command prompt:

```
python cases_on_contact_scenario/cases_on_contact_scenario.py
```


<!--custom.scenarios.connect_Scenario_CasesOnContact.start-->
<!--custom.scenarios.connect_Scenario_CasesOnContact.end-->

### Tests

⚠ Running tests might result in charges to your AWS account.


To find instructions for running these tests, see the [README](../../README.md#Tests)
in the `python` folder.



<!--custom.tests.start-->
<!--custom.tests.end-->

## Additional resources

- [Amazon Connect Administrator Guide](https://docs.aws.amazon.com/connect/latest/adminguide/what-is-amazon-connect.html)
- [Amazon Connect API Reference](https://docs.aws.amazon.com/connect/latest/APIReference/Welcome.html)
- [SDK for Python (Boto3) Amazon Connect reference](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/connect.html)

<!--custom.resources.start-->
<!--custom.resources.end-->

---

Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.

SPDX-License-Identifier: Apache-2.0
