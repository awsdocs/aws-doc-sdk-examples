# ElastiCache code examples for the SDK for Python (Boto3)

## Overview

Shows how to use the AWS SDK for Python (Boto3) to work with Amazon ElastiCache.

<!--custom.overview.start-->
<!--custom.overview.end-->

_ElastiCache is a fully managed, in-memory caching service compatible with Valkey, Memcached, and Redis OSS._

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

### Single actions

Code excerpts that show you how to call individual service functions.

- [CreateServerlessCache](serverless_public_endpoint_scenario/elasticache_serverless_public_endpoint_wrapper.py#L47)
- [DeleteServerlessCache](serverless_public_endpoint_scenario/elasticache_serverless_public_endpoint_wrapper.py#L134)
- [DescribeServerlessCaches](serverless_public_endpoint_scenario/elasticache_serverless_public_endpoint_wrapper.py#L101)

### Scenarios

Code examples that show you how to accomplish a specific task by calling multiple
functions within the same service.

- [Serverless Public Endpoint scenario](serverless_public_endpoint_scenario/elasticache_serverless_public_endpoint_scenario.py)


<!--custom.examples.start-->
<!--custom.examples.end-->

## Run the examples

### Instructions


<!--custom.instructions.start-->
<!--custom.instructions.end-->



#### Serverless Public Endpoint scenario

This example shows you how to do the following:

- Create a serverless Valkey cache with a public endpoint.
- Wait for the cache to become available.
- Describe the cache and verify public endpoint details.
- Display connection information for the public endpoint.
- Delete the serverless cache.

<!--custom.scenario_prereqs.elasticache_Scenario_ServerlessPublicEndpoint.start-->
<!--custom.scenario_prereqs.elasticache_Scenario_ServerlessPublicEndpoint.end-->

Start the example by running the following at a command prompt:

```
python serverless_public_endpoint_scenario/elasticache_serverless_public_endpoint_scenario.py
```


<!--custom.scenarios.elasticache_Scenario_ServerlessPublicEndpoint.start-->
<!--custom.scenarios.elasticache_Scenario_ServerlessPublicEndpoint.end-->

### Tests

⚠ Running tests might result in charges to your AWS account.


To find instructions for running these tests, see the [README](../../README.md#Tests)
in the `python` folder.



<!--custom.tests.start-->
<!--custom.tests.end-->

## Additional resources

- [ElastiCache User Guide](https://docs.aws.amazon.com/AmazonElastiCache/latest/red-ug/WhatIs.html)
- [ElastiCache API Reference](https://docs.aws.amazon.com/AmazonElastiCache/latest/APIReference/Welcome.html)
- [SDK for Python (Boto3) ElastiCache reference](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/elasticache.html)

<!--custom.resources.start-->
<!--custom.resources.end-->

---

Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.

SPDX-License-Identifier: Apache-2.0
