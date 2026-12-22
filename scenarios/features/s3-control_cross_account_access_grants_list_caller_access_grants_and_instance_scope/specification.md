# Amazon S3 Access Grants Cross-Account Access Specification

This specification describes a scenario that demonstrates the new cross-account access grants feature in Amazon S3 Access Grants. The scenario shows how to configure an S3 Access Grants instance to allow cross-account access using the new `InstanceScope` parameter on `ListCallerAccessGrants` and `GetDataAccess` operations. This feature enables callers in one AWS account to discover and use access grants from S3 Access Grants instances in other AWS accounts, simplifying cross-account S3 data access management.

### Resources

- Account A (grantor/data owner) and Account B (grantee/data consumer). The scenario also runs in a single account, where that one account plays both roles.
- A private S3 bucket in Account A containing data to share
- An IAM role in Account A that S3 Access Grants assumes to vend credentials
- An IAM role in Account B that will be the grantee, and that the caller can assume

Create the resources with a CloudFormation stack, using the template in the example folder (`setup.yaml`). Reuse the stack if it already exists. Prompt the user to delete the stack at the end of the scenario, and only delete a stack that the scenario created. The template creates both roles in the caller's account, so the scenario works in one account. To use a real second account, create an equivalent grantee role there.

### Relevant documentation

- [S3 Access Grants overview](https://docs.aws.amazon.com/AmazonS3/latest/userguide/access-grants.html)
- [S3 Access Grants cross-account access](https://docs.aws.amazon.com/AmazonS3/latest/userguide/access-grants-cross-accounts.html)
- [CreateAccessGrantsInstance API](https://docs.aws.amazon.com/AmazonS3/latest/API/API_control_CreateAccessGrantsInstance.html)
- [CreateAccessGrantsLocation API](https://docs.aws.amazon.com/AmazonS3/latest/API/API_control_CreateAccessGrantsLocation.html)
- [CreateAccessGrant API](https://docs.aws.amazon.com/AmazonS3/latest/API/API_control_CreateAccessGrant.html)
- [PutAccessGrantsInstanceResourcePolicy API](https://docs.aws.amazon.com/AmazonS3/latest/API/API_control_PutAccessGrantsInstanceResourcePolicy.html)
- [ListCallerAccessGrants API](https://docs.aws.amazon.com/AmazonS3/latest/API/API_control_ListCallerAccessGrants.html)
- [GetDataAccess API](https://docs.aws.amazon.com/AmazonS3/latest/API/API_control_GetDataAccess.html)
- [DeleteAccessGrant API](https://docs.aws.amazon.com/AmazonS3/latest/API/API_control_DeleteAccessGrant.html)
- [DeleteAccessGrantsLocation API](https://docs.aws.amazon.com/AmazonS3/latest/API/API_control_DeleteAccessGrantsLocation.html)
- [DeleteAccessGrantsInstance API](https://docs.aws.amazon.com/AmazonS3/latest/API/API_control_DeleteAccessGrantsInstance.html)
- [S3 Access Grants error codes](https://docs.aws.amazon.com/AmazonS3/latest/developerguide/ErrorResponses.html)

### API Actions Used

- [CreateAccessGrantsInstance](https://docs.aws.amazon.com/AmazonS3/latest/API/API_control_CreateAccessGrantsInstance.html) — Creates an S3 Access Grants instance in Account A.
- [CreateAccessGrantsLocation](https://docs.aws.amazon.com/AmazonS3/latest/API/API_control_CreateAccessGrantsLocation.html) — Registers an S3 data location in Account A's Access Grants instance.
- [CreateAccessGrant](https://docs.aws.amazon.com/AmazonS3/latest/API/API_control_CreateAccessGrant.html) — Creates a grant giving Account B's IAM principal access to S3 data in Account A.
- [PutAccessGrantsInstanceResourcePolicy](https://docs.aws.amazon.com/AmazonS3/latest/API/API_control_PutAccessGrantsInstanceResourcePolicy.html) — Attaches a resource policy to Account A's Access Grants instance to allow cross-account API calls from Account B.
- [ListCallerAccessGrants](https://docs.aws.amazon.com/AmazonS3/latest/API/API_control_ListCallerAccessGrants.html) — Lists the access grants available to the caller. **New**: Supports the `InstanceScope` parameter to include cross-account Access Grants instances.
- [GetDataAccess](https://docs.aws.amazon.com/AmazonS3/latest/API/API_control_GetDataAccess.html) — Returns temporary credentials granting access to S3 data. **New**: Supports the `InstanceScope` parameter for cross-account credential vending.
- [DeleteAccessGrant](https://docs.aws.amazon.com/AmazonS3/latest/API/API_control_DeleteAccessGrant.html) — Deletes an access grant.
- [DeleteAccessGrantsLocation](https://docs.aws.amazon.com/AmazonS3/latest/API/API_control_DeleteAccessGrantsLocation.html) — Deregisters a location from the Access Grants instance.
- [DeleteAccessGrantsInstance](https://docs.aws.amazon.com/AmazonS3/latest/API/API_control_DeleteAccessGrantsInstance.html) — Deletes the S3 Access Grants instance.

## Scenario

This scenario demonstrates cross-account S3 data access using S3 Access Grants with the new `InstanceScope` parameter. Account A (the grantor) sets up an Access Grants instance, registers a data location, configures a resource policy for cross-account access, and creates a grant for an IAM principal in Account B. Account B (the grantee) then uses `ListCallerAccessGrants` with the `InstanceScope` parameter to discover available cross-account grants, and uses `GetDataAccess` with the `InstanceScope` parameter to obtain temporary credentials for accessing Account A's S3 data.

### Setup

#### Prerequisites

1. The CloudFormation stack from the Resources section is deployed. It provides the bucket, the data access role, and the grantee role.
2. The data access role trusts `access-grants.s3.amazonaws.com` (`sts:AssumeRole`, `sts:SetSourceIdentity`, `sts:SetContext`) and has S3 permissions on the bucket.
3. The grantee role has IAM permissions to call `s3:ListCallerAccessGrants` and `s3:GetDataAccess`, and the caller can assume it.
4. The account has no S3 Access Grants instance in the Region. There can be only one instance per Region per account, and the scenario deletes the instance it creates.
5. Upload a sample object (`shared-data/hello.txt`) to the bucket before Step 1.

### Step 1: Create an S3 Access Grants instance in Account A

Call `CreateAccessGrantsInstance` to create an Access Grants instance in Account A. There can be only one instance per Region per account.

- **AccountId** (required): The 12-digit AWS account ID of Account A.
- **IdentityCenterArn** (optional): ARN of an IAM Identity Center instance, if using directory identities. Not required for IAM-only cross-account access.
- **Tags** (optional): Key-value tags for the instance.

**Expected response:**
- `AccessGrantsInstanceId` — The instance ID (always `default`).
- `AccessGrantsInstanceArn` — The ARN of the Access Grants instance.
- `CreatedAt` — Timestamp of creation.

### Step 2: Register a data location in Account A

Call `CreateAccessGrantsLocation` to register the S3 data location that will be shared cross-account.

- **AccountId** (required): Account A's account ID.
- **LocationScope** (required): The S3 URI of the data location, for example `s3://DOC-EXAMPLE-BUCKET` or `s3://DOC-EXAMPLE-BUCKET/shared-data/`.
- **IAMRoleArn** (required): The ARN of the IAM role in Account A that S3 Access Grants assumes to vend temporary credentials. This role must have S3 permissions scoped to the registered location.
- **Tags** (optional): Key-value tags.

**Expected response:**
- `AccessGrantsLocationId` — The auto-generated location ID.
- `AccessGrantsLocationArn` — The ARN of the registered location.
- `LocationScope` — The registered S3 URI.
- `IAMRoleArn` — The IAM role ARN.
- `CreatedAt` — Timestamp.

### Step 3: Configure a cross-account resource policy on the Access Grants instance

Call `PutAccessGrantsInstanceResourcePolicy` to attach a resource policy to Account A's Access Grants instance that permits Account B to make cross-account API calls.

- **AccountId** (required): Account A's account ID.
- **Policy** (required): A JSON resource policy document that grants Account B permissions. The policy should allow the following actions for Account B's principal:
  - `s3:ListCallerAccessGrants` — So Account B can discover its grants.
  - `s3:GetDataAccess` — So Account B can obtain temporary credentials.
  - Optionally, `s3:ListAccessGrants` and `s3:ListAccessGrantsLocations` for broader visibility.
  The resource in the policy should be Account A's Access Grants instance ARN (e.g., `arn:aws:s3:<region>:<account-a-id>:access-grants/default`).
- **Organization** (optional): The AWS Organizations ID, if restricting to an organization.

**Expected response:**
- `Policy` — The resource policy that was set.
- `Organization` — The organization ID (if provided).
- `CreatedAt` — Timestamp.

### Step 4: Create an access grant for Account B's IAM principal

Call `CreateAccessGrant` to create a grant that gives Account B's IAM principal access to specific S3 data in Account A.

- **AccountId** (required): Account A's account ID.
- **AccessGrantsLocationId** (required): The location ID from Step 2.
- **AccessGrantsLocationConfiguration** (optional): Contains `S3SubPrefix` to narrow the grant scope within the registered location. The scenario uses `shared-data/*`.
- **Grantee** (required): An object specifying:
  - `GranteeType`: `IAM` (for cross-account IAM principal).
  - `GranteeIdentifier`: The ARN of Account B's IAM role or user (e.g., `arn:aws:iam::<account-b-id>:role/CrossAccountRole`).
- **Permission** (required): One of `READ`, `WRITE`, or `READWRITE`.
- **S3PrefixType** (optional): Set to `Object` if the grant scope is a single object.
- **Tags** (optional): Key-value tags.

**Expected response:**
- `AccessGrantId` — The auto-generated grant ID.
- `AccessGrantArn` — The ARN of the grant.
- `Grantee` — The grantee details.
- `GrantScope` — The full S3 path of the grant scope.
- `Permission` — The permission level granted.
- `CreatedAt` — Timestamp.

### Step 5: List cross-account access grants from Account B (using InstanceScope)

Call AWS STS `AssumeRole` to assume the grantee role, so that requests are signed as Account B's principal. The grants are matched against the caller's identity, so the grantee's credentials are required for this step and the next. Then, as the grantee, call `ListCallerAccessGrants` with the new `InstanceScope` parameter to discover grants that Account A has made available cross-account. This is the key new feature: previously, `ListCallerAccessGrants` could only list grants within the caller's own account. With the `InstanceScope` parameter, callers can discover grants from Access Grants instances in other accounts.

- **AccountId** (required): Account A's account ID (the grantor account that owns the Access Grants instance).
- **InstanceScope** (new, optional): The scope of instances to list grants from. `SELF` lists grants from the instance of the account in the request. `ALL` also lists grants from instances shared with the caller's account, for example through AWS Resource Access Manager.
- **GrantScope** (optional): An S3 path fragment to filter results (e.g., `s3://DOC-EXAMPLE-BUCKET/shared-data/`).
- **AllowedByApplication** (optional): Filter to return only grants authorized for applications.
- **MaxResults** (optional): Maximum number of results (0–1000).
- **NextToken** (optional): Pagination token for retrieving the next page.

**Expected response:**
- `CallerAccessGrantsList` — An array of `ListCallerAccessGrantsEntry` objects, each containing:
  - `GrantScope` — The S3 path of the granted data.
  - `Permission` — The access level (`READ`, `WRITE`, or `READWRITE`).
  - `AccessGrantsInstanceArn` — The ARN of the instance that holds the grant.
  - `ApplicationArn` — The application ARN, if applicable.
- `NextToken` — Pagination token for additional results.

Handle pagination by repeating the call with the returned `NextToken` until no more tokens are returned.

### Step 6: Obtain temporary credentials using GetDataAccess with InstanceScope

From Account B, call `GetDataAccess` with the new `InstanceScope` parameter to request temporary credentials for accessing Account A's S3 data. The `InstanceScope` parameter enables the caller to request credentials from a cross-account Access Grants instance.

- **AccountId** (required): Account A's account ID.
- **Target** (required): The S3 URI of the data to access (e.g., `s3://DOC-EXAMPLE-BUCKET/shared-data/report.csv`). Must match or be within a grant scope discovered in Step 5.
- **Permission** (required): The type of access — `READ`, `WRITE`, or `READWRITE`.
- **InstanceScope** (new, optional): The scope of Access Grants instances to consider when matching grants. `SELF` or `ALL`. Use `ALL` for cross-account credential vending.
- **TargetType** (optional): Set to `Object` if the target is a specific object path.
- **Privilege** (optional): `Default` (scope of closest matching grant) or `Minimal` (scope exactly matching the requested target).
- **DurationSeconds** (optional): Duration of the temporary credentials in seconds (900–43200, default 3600).
- **AuditContext** (optional): Context string for CloudTrail auditing.

**Expected response:**
- `Credentials` — Temporary STS credentials containing:
  - `AccessKeyId` — The access key.
  - `SecretAccessKey` — The secret key.
  - `SessionToken` — The session token.
  - `Expiration` — When the credentials expire.
- `MatchedGrantTarget` — The S3 URI of the matched grant.
- `Grantee` — Information about the grantee, including `GranteeIdentifier` and `GranteeType`.

### Step 7: Access S3 data using the temporary credentials

Use the temporary credentials obtained in Step 6 to call S3 `GetObject` on `shared-data/hello.txt` in Account A and print its content. This step is outside the scope of the S3 Control API actions, but validates that the access grant works end-to-end. Let errors from this call propagate, so that a failed grant is not reported as a success.

### Cleanup

Clean up all resources in reverse order. Resources must be deleted in the correct order due to dependencies.

1. **Delete the access grant**: Call `DeleteAccessGrant` with Account A's account ID and the `AccessGrantId` from Step 4.
   - **AccountId** (required): Account A's account ID.
   - **AccessGrantId** (required): The grant ID to delete.

2. **Delete the registered location**: Call `DeleteAccessGrantsLocation` with Account A's account ID and the `AccessGrantsLocationId` from Step 2. Note: All grants associated with this location must be deleted first.
   - **AccountId** (required): Account A's account ID.
   - **AccessGrantsLocationId** (required): The location ID to deregister.

3. **Delete the Access Grants instance**: Call `DeleteAccessGrantsInstance` with Account A's account ID. Note: All locations must be deleted first.
   - **AccountId** (required): Account A's account ID.

4. **Delete the sample object** from the bucket, then offer to delete the CloudFormation stack (the bucket must be empty first).

### Outcome

After completing this scenario:
- An S3 Access Grants instance was created and configured for cross-account access in Account A.
- A resource policy was applied to allow Account B to make cross-account API calls.
- An access grant was created for Account B's IAM principal.
- Account B successfully used `ListCallerAccessGrants` with the `InstanceScope` parameter to discover cross-account grants.
- Account B successfully used `GetDataAccess` with the `InstanceScope` parameter to obtain temporary credentials from a cross-account Access Grants instance.
- Temporary credentials were used to access S3 data in Account A from Account B.
- All resources were cleaned up in the correct dependency order.

## Errors

| Action | Exception | Handling |
|--------|-----------|----------|
| CreateAccessGrantsInstance | `AccessGrantsInstanceAlreadyExists` (HTTP 409) | Check if an Access Grants instance already exists in the Region. Use the existing instance or choose a different Region. |
| CreateAccessGrantsLocation | `AccessGrantsLocationAlreadyExistsError` (HTTP 409) | The location is already registered. Retrieve the existing location ID and use it for grant creation. |
| CreateAccessGrant | `AccessGrantAlreadyExists` (HTTP 409) | A grant with the same parameters already exists. Retrieve the existing grant or adjust the grant parameters. |
| PutAccessGrantsInstanceResourcePolicy | `InvalidResourcePolicy` (HTTP 400) | The resource policy JSON is malformed or contains invalid permissions. Validate the policy syntax and ensure the principal, actions, and resource ARN are correct. |
| ListCallerAccessGrants | `AccessGrantsInstanceNotExistsError` (HTTP 404) | The specified Access Grants instance does not exist in the target account. Verify the AccountId and that an instance has been created in the correct Region. |
| GetDataAccess | `AccessGrantsInstanceNotExistsError` (HTTP 404) | No Access Grants instance exists for the specified account. Confirm the instance exists and the resource policy allows cross-account access. |
| DeleteAccessGrant | `AccessGrantsInstanceNotExistsError` (HTTP 404) | The Access Grants instance or grant does not exist. Verify the AccountId and grant ID are correct. |
| DeleteAccessGrantsLocation | `AccessGrantsLocationNotEmptyError` (HTTP 400) | The location still has associated grants. Delete all grants for this location before deleting the location. |
| DeleteAccessGrantsInstance | `AccessGrantsInstanceNotEmptyError` (HTTP 400) | The instance still has registered locations. Delete all locations (and their grants) before deleting the instance. |

## Metadata

| Action/Scenario | Metadata File | Metadata Key |
|-----------------|---------------|--------------|
| S3 Control Cross-Account Access Grants Scenario | s3-control_metadata.yaml | s3-control_Scenario_CrossAccountAccessGrants |
| CreateAccessGrantsInstance | s3-control_metadata.yaml | s3-control_CreateAccessGrantsInstance |
| CreateAccessGrantsLocation | s3-control_metadata.yaml | s3-control_CreateAccessGrantsLocation |
| CreateAccessGrant | s3-control_metadata.yaml | s3-control_CreateAccessGrant |
| PutAccessGrantsInstanceResourcePolicy | s3-control_metadata.yaml | s3-control_PutAccessGrantsInstanceResourcePolicy |
| ListCallerAccessGrants | s3-control_metadata.yaml | s3-control_ListCallerAccessGrants |
| GetDataAccess | s3-control_metadata.yaml | s3-control_GetDataAccess |
| DeleteAccessGrant | s3-control_metadata.yaml | s3-control_DeleteAccessGrant |
| DeleteAccessGrantsLocation | s3-control_metadata.yaml | s3-control_DeleteAccessGrantsLocation |
| DeleteAccessGrantsInstance | s3-control_metadata.yaml | s3-control_DeleteAccessGrantsInstance |
