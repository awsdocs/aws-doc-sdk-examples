# Amazon Connect code examples for the SDK for Python (Boto3)

## Overview

Shows how to use the AWS SDK for Python (Boto3) to work with Amazon Connect.

<!--custom.overview.start-->
<!--custom.overview.end-->

_Amazon Connect is an omnichannel cloud contact center that helps you provide customer service at scale._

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
Each scenario has its own `requirements.txt` in its folder, so run the install command from
that folder.
<!--custom.prerequisites.end-->

### Get started

- [Hello Amazon Connect](acs_describe_contact_api_contact_lens_section_scenario/connect_hello.py#L17) (`ListInstances`)

### Scenarios

Code examples that show you how to accomplish a specific task by calling multiple
functions within the same service.

- [Cases on Contact scenario](cases_on_contact_scenario/cases_on_contact_scenario.py)
- [Retrieve Contact Lens analytics configuration](acs_describe_contact_api_contact_lens_section_scenario/acs_describe_contact_api_contact_lens_section_scenario.py)

### Actions
_Actions_ are code excerpts from larger programs and must be run in context. While actions show you how to call individual service functions, you can see actions in context in their related scenarios.

- [DescribeContact](acs_describe_contact_api_contact_lens_section_scenario/connect_wrapper.py#L47)
- [ListInstances](acs_describe_contact_api_contact_lens_section_scenario/connect_wrapper.py#L89)
- [SearchContacts](cases_on_contact_scenario/cases_on_contact_wrapper.py#L90)


<!--custom.examples.start-->
<!--custom.examples.end-->

## Run the examples

### Instructions


<!--custom.instructions.start-->
<!--custom.instructions.end-->

#### Hello Amazon Connect

This example shows you how to get started using Amazon Connect.

```
python acs_describe_contact_api_contact_lens_section_scenario/connect_hello.py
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

#### Retrieve Contact Lens analytics configuration

This example shows you how to retrieve and inspect the Contact Lens conversational analytics configuration from the DescribeContact API response.

- List Amazon Connect instances and select one.
- Call DescribeContact to retrieve contact details with Contact Lens configuration.
- Extract and inspect the analytics configuration including language, redaction, sentiment, summary, and channel settings.
- Display a summary of the full analytics configuration.

<!--custom.scenario_prereqs.connect_Scenario_DescribeContactContactLens.start-->
You need the contact ID of a completed contact that went through a flow with Contact Lens
conversational analytics enabled. If you already have such a contact, use its ID.

To create a sample contact, follow the [integration test instructions](#tests). The CloudFormation
template creates an Amazon Connect instance and a chat flow. The integration test starts a chat
and waits for the flow to end it. In that instance, open **Contact search**, find the completed
chat, and copy its **Contact ID**. Run the example from `python/example_code/connect`,
select the same instance, and enter the contact ID when prompted.
<!--custom.scenario_prereqs.connect_Scenario_DescribeContactContactLens.end-->

Start the example by running the following at a command prompt:

```
python acs_describe_contact_api_contact_lens_section_scenario/acs_describe_contact_api_contact_lens_section_scenario.py
```


<!--custom.scenarios.connect_Scenario_DescribeContactContactLens.start-->
<!--custom.scenarios.connect_Scenario_DescribeContactContactLens.end-->

### Tests

⚠ Running tests might result in charges to your AWS account.


To find instructions for running these tests, see the [README](../../README.md#Tests)
in the `python` folder.



<!--custom.tests.start-->
The integration test needs the CloudFormation stack from `resources/cfn_template.yaml`.
Amazon Connect limits how many instances an account can create or delete in 30 days, so deploy
the stack once and reuse it:

```
cd acs_describe_contact_api_contact_lens_section_scenario
aws cloudformation deploy --stack-name ContactLensDescribeContactFixture --template-file resources/cfn_template.yaml
python -m pytest -m integ
```

Set `CONNECT_STACK_NAME` if you use a different stack name. Each run starts one short chat
contact. The test is skipped when the stack doesn't exist.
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
