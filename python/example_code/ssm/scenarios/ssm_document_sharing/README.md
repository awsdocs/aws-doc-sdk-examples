# Share SSM Documents with Organizations and OUs Using RAM

This example demonstrates how to use the AWS SDK for Python (Boto3) with AWS Systems Manager (SSM) and AWS Resource Access Manager (RAM) to share SSM documents with AWS Organizations and Organizational Units (OUs).

The account must be part of an AWS Organization. If it isn't, the scenario explains how to create one and ends without creating anything.

## Overview

Previously, SSM document sharing was limited to individual AWS account IDs (up to 1,000) via `ModifyDocumentPermission`. With RAM integration, administrators can now share documents with an entire organization or specific OUs, greatly simplifying document distribution in multi-account environments.

## Organization setup

Before sharing, the scenario checks the account's organization status and asks before creating anything:

- **No organization:** the scenario explains that an organization is required, links to the AWS Organizations guide for creating one, and ends without creating anything or asking about cleanup. Create an organization, then run the scenario again.
- **Management account of an organization:** creates two OUs under the root and turns on RAM sharing with the organization. Cleanup deletes the OUs but leaves RAM sharing with the organization turned on, because it is a setting for the whole organization.
- **Member account:** creates nothing. You enter the ARNs of existing OUs instead.

The scenario only deletes documents that it creates. If you enter the name of a document that already exists, it asks for a different name.

## Timing

RAM can take a few minutes to recognize new OUs. The first time RAM sharing is turned on for an organization, it can take longer. The scenario retries creating the share for about 6 minutes. If RAM still hasn't recognized the OU, the scenario says so and asks whether to clean up. It is safe to run the scenario again: setup turns RAM sharing on again, which has cleared the delay in testing.

Cleanup also waits for the share. A share can't be deleted while one of its associations is still being updated, so cleanup retries for up to about a minute before it gives up.

## Scenario Steps

1. **Setup**: Create an SSM Automation document for sharing.
2. **Step 1**: Share the document with an organization or OU using RAM `CreateResourceShare`.
3. **Step 2**: Verify the RAM resource share status using `GetResourceShares`.
4. **Step 3**: Add an additional OU to the resource share using `AssociateResourceShare`.
5. **Step 4**: Verify the resource share from RAM using `GetResourceShares`. A RAM-shared document can't use SSM's account-level permission APIs.
6. **Step 5**: Compare with direct account-level sharing on a second document using `ModifyDocumentPermission` and `DescribeDocumentPermission`.
7. **Step 6**: List documents to confirm visibility using `ListDocuments`.
8. **Cleanup**: Remove all resources in the correct dependency order.

## AWS Services Used

### AWS Systems Manager (SSM)
- `CreateDocument` - Creates an SSM document.
- `DescribeDocument` - Describes SSM document metadata.
- `ModifyDocumentPermission` - Shares a document with specific accounts.
- `DescribeDocumentPermission` - Describes sharing configuration.
- `ListDocuments` - Lists SSM documents with optional filtering.
- `DeleteDocument` - Deletes an SSM document.

### AWS Resource Access Manager (RAM)
- `CreateResourceShare` - Creates a resource share with specified resources/principals.
- `AssociateResourceShare` - Adds principals or resources to a share.
- `GetResourceShares` - Retrieves resource share details.
- `DisassociateResourceShare` - Removes principals or resources from a share.
- `DeleteResourceShare` - Deletes a resource share.

## Prerequisites

- Python 3.9 or later
- An AWS account that is part of an AWS Organization. The organization must
  already exist. If the account has none, the scenario explains how to create
  one and ends. In the management account, the scenario creates the OUs it needs
  and turns on RAM sharing with the organization. In a member account, you enter
  the ARNs of existing OUs.
- IAM permissions for SSM, RAM, AWS Organizations, and AWS CloudFormation

## Setup

1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

2. Configure AWS credentials (via environment variables, AWS CLI, or IAM role).

## Running the Scenario

```bash
python scenario_share_ssm_documents.py
```

The scenario is interactive and will prompt you for:
- Whether to create two OUs and turn on RAM sharing, in the management account
  of an organization
- A unique name for the SSM document (the scenario asks again if the name is already used)
- A name for the RAM resource share
- The ARN of a target organization or OU, if the scenario didn't create OUs
- Whether to add a second OU
- Whether to demonstrate direct account-level sharing, and an account ID to share with
- Whether to clean up resources

## Running Tests

Run from this folder:

```bash
python -m pytest test/test_scenario_share_ssm_documents.py -v -m integ
```

The first integration test runs the whole scenario against real AWS. It needs
the management account of an existing organization, and is skipped in any other
account. It creates two OUs, RAM shares, and SSM documents, and deletes them
when it finishes. It takes several minutes, because RAM can take a few minutes
to recognize newly created OUs.

The second integration test runs only in an account with no organization. It
checks that the scenario ends with instructions and creates nothing. It is
skipped in any account that has an organization.

**Note**: Integration tests create real AWS resources. Run in a test/dev account.

## File Structure

```
ssm_document_sharing/
|-- organization_setup.py                       # Creates the OUs with CloudFormation
|-- ssm_wrapper.py                              # SSM document wrapper class
|-- ram_wrapper.py                              # RAM resource share wrapper class
|-- scenario_share_ssm_documents.py             # Main interactive scenario
|-- requirements.txt                            # Python dependencies
|-- README.md                                   # This file
`-- test/
    |-- conftest.py                             # Shared test fixtures
    `-- test_scenario_share_ssm_documents.py    # Integration test
```
