# Amazon SNS CloudWatch Alarm Notification Scenario

This example demonstrates the canonical operational-alerting pattern using Amazon SNS and Amazon CloudWatch.

## What it demonstrates

1. **Create an SNS topic** for alarm notifications.
2. **Subscribe an email endpoint** to the topic.
3. **Set the topic display name** for readable email subjects.
4. **Create a CloudWatch metric alarm** that publishes to the SNS topic when CPU exceeds 70%.
5. **Publish a test notification** to verify the pipeline.
6. **Describe the alarm** to confirm its configuration.
7. **Clean up** all resources.

## Prerequisites

- Python 3.9+
- An AWS account with appropriate permissions for SNS and CloudWatch.
- AWS credentials configured (e.g., via `aws configure` or environment variables).

## Setup

```bash
python -m pip install -r requirements.txt
```

## Running the scenario

```bash
python sns_cloudwatch_alarm_scenario.py --email your-email@example.com
```

## Running the tests

```bash
pytest test_sns_cloudwatch_alarm_scenario.py -v
```

> **Note:** Integration tests create real AWS resources and may incur charges. Resources are cleaned up automatically after each test.

## File structure

```
├── sns_wrapper.py                           # Wrapper classes for SNS and CloudWatch
├── sns_cloudwatch_alarm_scenario.py         # Main scenario script
├── test_sns_cloudwatch_alarm_scenario.py    # Integration tests
├── sns_metadata.yaml                        # Metadata for documentation generation
├── requirements.txt                         # Python dependencies
└── README.md                                # This file
```
