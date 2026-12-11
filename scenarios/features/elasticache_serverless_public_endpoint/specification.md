# Amazon ElastiCache Serverless Public Endpoint Specification

This specification defines a scenario demonstrating the new **Serverless Public Endpoint** feature in Amazon ElastiCache. The scenario walks through creating a serverless Valkey cache with a public endpoint (accessible over the internet without VPC configuration), verifying its availability, describing the cache to confirm the public connection type and endpoint address, and then cleaning up by deleting the cache. This feature eliminates the need for VPC configuration when accessing serverless caches, and requires IAM authentication for all connections. Public endpoints are available on ElastiCache Serverless for Valkey 9.0 or later.

> **DRAFT** — This specification is a draft and may be subject to change.

### Resources

- No additional AWS resources are required beyond an AWS account with permissions to create ElastiCache resources.
- IAM permissions must include `elasticache:CreateServerlessCache`, `elasticache:DescribeServerlessCaches`, `elasticache:DeleteServerlessCache`, and `elasticache:Connect`.
- The IAM identity must have permission to create caches with a public endpoint, which can be restricted using the `elasticache:ConnectionType` condition key.

### Relevant documentation

- [What is Amazon ElastiCache?](https://docs.aws.amazon.com/AmazonElastiCache/latest/dg/WhatIs.html)
- [How ElastiCache works](https://docs.aws.amazon.com/AmazonElastiCache/latest/dg/WhatIs.corecomponents.html)
- [Create a Valkey serverless cache with a public endpoint](https://docs.aws.amazon.com/AmazonElastiCache/latest/dg/serverless-public-endpoints-chapter.html)
- [Connect to a cache with a public endpoint](https://docs.aws.amazon.com/AmazonElastiCache/latest/dg/connecting-public-endpoint.html)
- [CreateServerlessCache API Reference](https://docs.aws.amazon.com/AmazonElastiCache/latest/APIReference/API_CreateServerlessCache.html)
- [DescribeServerlessCaches API Reference](https://docs.aws.amazon.com/AmazonElastiCache/latest/APIReference/API_DescribeServerlessCaches.html)
- [DeleteServerlessCache API Reference](https://docs.aws.amazon.com/AmazonElastiCache/latest/APIReference/API_DeleteServerlessCache.html)
- [Using identity-based policies (IAM policies) for Amazon ElastiCache](https://docs.aws.amazon.com/AmazonElastiCache/latest/dg/IAM.IdentityBasedPolicies.html)

### API Actions Used

- [CreateServerlessCache](https://docs.aws.amazon.com/AmazonElastiCache/latest/APIReference/API_CreateServerlessCache.html) — Creates a serverless cache with the specified configuration, including the new `ConnectionType` parameter for public endpoint access.
- [DescribeServerlessCaches](https://docs.aws.amazon.com/AmazonElastiCache/latest/APIReference/API_DescribeServerlessCaches.html) — Returns information about a specific serverless cache or all serverless caches in the account.
- [DeleteServerlessCache](https://docs.aws.amazon.com/AmazonElastiCache/latest/APIReference/API_DeleteServerlessCache.html) — Deletes a specified existing serverless cache.

---

## Hello ElastiCache

### Overview

The Hello ElastiCache example demonstrates the simplest possible interaction with the Amazon ElastiCache service: calling `DescribeServerlessCaches` to list existing serverless caches in the account. This verifies that the SDK client is correctly configured and that the caller has the necessary permissions.

### Steps

1. Create an ElastiCache client.
2. Call `DescribeServerlessCaches` with no parameters (or with a `MaxResults` of 10).
3. Print the name, engine, status, and connection type of each returned serverless cache.
4. If no caches exist, print a message indicating that no serverless caches were found.

### Expected Output

A list of serverless caches in the account, showing each cache's name, engine type, status, and connection type (VPC or public). If no caches exist, a message stating that no serverless caches are found.

---

## Scenario

This scenario demonstrates the complete lifecycle of creating and managing an Amazon ElastiCache Serverless cache with a **public endpoint** — the new feature that allows internet-accessible caches without any VPC configuration. The scenario covers cache creation, status polling, endpoint verification, and cleanup.

### Setup

1. **Initialize the ElastiCache client** — Create an ElastiCache service client configured for the desired AWS Region.
2. **Define cache parameters** — Prepare the following configuration:
   - `ServerlessCacheName`: A unique name for the cache (e.g., `my-public-valkey-cache`).
   - `Engine`: `valkey`
   - `MajorEngineVersion`: `9` (required for public endpoints — Valkey 9.0 or later).
   - `ConnectionType`: `public` (the new parameter enabling internet-accessible endpoints).
   - `UserGroupId`: `default.iam-user-group` (system-managed IAM user group; all users must use IAM authentication).

### Step 1: Create a serverless cache with a public endpoint

Call `CreateServerlessCache` with the parameters defined in Setup. The key new parameter is `ConnectionType` set to `public`, which instructs ElastiCache to create a publicly accessible cache endpoint instead of a VPC endpoint.

**API Action:** `CreateServerlessCache`

**Key Request Parameters:**
| Parameter | Type | Required | Description |
|---|---|---|---|
| `ServerlessCacheName` | String | Yes | User-provided identifier for the serverless cache. Stored as lowercase. |
| `Engine` | String | Yes | The cache engine. Use `valkey` for this scenario. |
| `MajorEngineVersion` | String | No | Engine version. Must be `9` or later for public endpoints. |
| `ConnectionType` | String | No | Connection type for the cache. Set to `public` for a public endpoint, or `vpc` (default) for a VPC endpoint. This is the new parameter enabling the Serverless Public Endpoint feature. |
| `UserGroupId` | String | No | The identifier of the user group. For public endpoints, all users must use IAM authentication. Use `default.iam-user-group` for the system-managed IAM user group. |
| `Description` | String | No | Optional description for the cache. Max 255 characters. |
| `CacheUsageLimits` | Object | No | Sets storage and ECPU limits. Contains `DataStorage` (with `Maximum` in GB) and `ECPUPerSecond` (with `Maximum`). |
| `KmsKeyId` | String | No | ARN of the customer managed KMS key for at-rest encryption. Defaults to a service-managed key. |
| `NetworkType` | String | No | IP protocol version: `ipv4`, `ipv6`, or `dual_stack`. Defaults to `ipv4`. |
| `Tags` | Array of Tag | No | Key-value pairs for tagging the resource. |
| `SnapshotRetentionLimit` | Integer | No | Number of days to retain automatic snapshots (max 35). |
| `DailySnapshotTime` | String | No | Time (UTC) for daily snapshots. Default is no automatic snapshots. |

**Note:** When `ConnectionType` is set to `public`, the `SubnetIds` and `SecurityGroupIds` parameters are not applicable and should be omitted. The cache is accessible over the internet, not through a VPC.

**Key Response Fields:**
| Field | Type | Description |
|---|---|---|
| `ServerlessCache.ServerlessCacheName` | String | The name of the created cache. |
| `ServerlessCache.Status` | String | Cache status — initially `creating`. |
| `ServerlessCache.Engine` | String | The cache engine (e.g., `valkey`). |
| `ServerlessCache.MajorEngineVersion` | String | The engine major version. |
| `ServerlessCache.ConnectionType` | String | The connection type (`public` or `vpc`). |
| `ServerlessCache.Endpoint.Address` | String | The public DNS endpoint address for the cache. |
| `ServerlessCache.Endpoint.Port` | Integer | The port number (typically 6379). |
| `ServerlessCache.UserGroupId` | String | The associated user group. |
| `ServerlessCache.ARN` | String | The ARN of the cache resource. |

**Behavior:** The cache enters `creating` status. Creation typically completes in under a minute. The response includes the public endpoint address (e.g., `my-public-valkey-cache-x2e9hv.public.serverless.use1.cache.amazonaws.com`).

### Step 2: Wait for the cache to become available

Poll the cache status by calling `DescribeServerlessCaches` until the status transitions from `creating` to `available`. Implement a polling loop with appropriate backoff.

**API Action:** `DescribeServerlessCaches`

**Key Request Parameters:**
| Parameter | Type | Required | Description |
|---|---|---|---|
| `ServerlessCacheName` | String | No | The name of a specific serverless cache. If omitted, returns all serverless caches. |
| `MaxResults` | Integer | No | Maximum number of records to return. Default is 50. |
| `NextToken` | String | No | Pagination token from a prior response. |

**Key Response Fields:**
| Field | Type | Description |
|---|---|---|
| `ServerlessCaches` | Array of ServerlessCache | List of serverless cache objects. |
| `NextToken` | String | Pagination token for additional results. |

**Polling Pattern:**
1. Call `DescribeServerlessCaches` with the cache name.
2. Check the `Status` field of the returned cache object.
3. If `Status` is `available`, proceed to the next step.
4. If `Status` is `creating`, wait for a short interval (e.g., 5-10 seconds) and poll again.
5. Set a maximum polling timeout (e.g., 5 minutes) to avoid infinite loops.

### Step 3: Describe the cache and verify public endpoint details

Once the cache is available, call `DescribeServerlessCaches` one more time to retrieve the full cache details, including the public endpoint address, connection type, and engine version.

**API Action:** `DescribeServerlessCaches`

**Verification Checks:**
1. Confirm `ConnectionType` is `public`.
2. Note the `Endpoint.Address` — this is the public DNS name for connecting to the cache over the internet.
3. Confirm the `Engine` is `valkey` and `MajorEngineVersion` is `9` or later.
4. Confirm the `UserGroupId` is set (IAM authentication is required for public endpoints).
5. Print or log the endpoint address, port, connection type, and cache status.

**Note:** For public endpoint caches, the response will not include `SubnetIds` or `SecurityGroupIds`, since the cache is not deployed within a VPC.

### Step 4: Display connection information

After verifying the cache details, display the information needed to connect to the public endpoint:

1. **Endpoint Address** — The public DNS endpoint from `Endpoint.Address`.
2. **Port** — The port from `Endpoint.Port` (typically 6379).
3. **Authentication** — Public endpoints require IAM authentication and TLS 1.3. There are three connection methods:
   - **GLIDE client** — Handles IAM token generation and refresh automatically.
   - **Developer Toolkit for ElastiCache** — Generates the IAM authentication token for use with any Valkey client library.
   - **Manual SigV4 signing** — Generate the IAM authentication token manually using the AWS SDK.
4. **TLS** — All public endpoint connections require TLS 1.3.

This step is informational — it outputs the connection details to the console but does not establish a data-plane connection.

### Cleanup

1. **Delete the serverless cache** — Call `DeleteServerlessCache` to remove the cache created during the scenario.

**API Action:** `DeleteServerlessCache`

**Key Request Parameters:**
| Parameter | Type | Required | Description |
|---|---|---|---|
| `ServerlessCacheName` | String | Yes | The name of the serverless cache to delete. |
| `FinalSnapshotName` | String | No | Name of a final snapshot to take before deletion. Available for Valkey, Redis OSS, and Serverless Memcached. |

**Key Response Fields:**
| Field | Type | Description |
|---|---|---|
| `ServerlessCache.ServerlessCacheName` | String | Name of the cache being deleted. |
| `ServerlessCache.Status` | String | Cache status — set to `deleting`. |

2. **Verify deletion** — Optionally poll `DescribeServerlessCaches` until the cache is no longer found (a `ServerlessCacheNotFoundFault` error confirms deletion is complete).

### Outcome

Upon successful completion of the scenario:

1. A Valkey serverless cache was created with a **public endpoint** — accessible over the internet without any VPC configuration.
2. The cache reached `available` status, confirming it was operational.
3. The public endpoint address and connection details were retrieved and displayed, showing the `public` connection type.
4. Connection requirements were presented: IAM authentication and TLS 1.3 are mandatory for all public endpoint connections.
5. The cache was successfully deleted during cleanup, avoiding ongoing charges.

This scenario demonstrates the simplicity of the new Serverless Public Endpoint feature — developers can create an internet-accessible cache by specifying `ConnectionType: public` without dealing with VPC, subnet, or security group configuration.

---

## Errors

| Action | Exception | Handling |
|---|---|---|
| `CreateServerlessCache` | `ServerlessCacheAlreadyExistsFault` | A cache with the specified name already exists. Use a different name or delete the existing cache before retrying. |
| `DescribeServerlessCaches` | `ServerlessCacheNotFoundFault` | The specified cache was not found. During status polling, this may indicate the cache was deleted or the name is incorrect. Verify the cache name. |
| `DeleteServerlessCache` | `InvalidServerlessCacheStateFault` | The cache is not in a state that allows deletion (e.g., it is still creating or already deleting). Wait for the cache to reach a stable state before retrying. |

### Additional Error Context

- **`InvalidParameterValue`** (HTTP 400) — A parameter value is invalid. For public endpoints, ensure `MajorEngineVersion` is `9` or later and `ConnectionType` is either `public` or `vpc`.
- **`InvalidParameterCombination`** (HTTP 400) — Incompatible parameters were specified. For example, providing `SubnetIds` or `SecurityGroupIds` when `ConnectionType` is `public` may cause this error.
- **`ServerlessCacheQuotaForCustomerExceededFault`** (HTTP 400) — The account has reached the maximum number of serverless caches. Delete unused caches or request a quota increase.
- **`ServiceLinkedRoleNotFoundFault`** (HTTP 400) — The ElastiCache service-linked role was not found. Ensure the IAM service-linked role for ElastiCache exists in the account.
- **`InvalidCredentials`** (HTTP 408) — The provided credentials are not valid. Verify IAM credentials and permissions.
- **`UserGroupNotFound`** (HTTP 404) — The specified user group does not exist. Use the default `default.iam-user-group` or create a custom user group first.

---

## Metadata

| Action/Scenario | Metadata File | Metadata Key |
|---|---|---|
| ElastiCache Hello | elasticache_metadata.yaml | elasticache_Hello |
| ElastiCache Serverless Public Endpoint Basics Scenario | elasticache_metadata.yaml | elasticache_ServerlessPublicEndpoint |
| CreateServerlessCache | elasticache_metadata.yaml | elasticache_CreateServerlessCache |
| DescribeServerlessCaches | elasticache_metadata.yaml | elasticache_DescribeServerlessCaches |
| DeleteServerlessCache | elasticache_metadata.yaml | elasticache_DeleteServerlessCache |
