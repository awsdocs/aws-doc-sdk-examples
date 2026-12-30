# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

readme = "README.md"
saved_readme = "README.old.md"
doc_base_url = "https://docs.aws.amazon.com"
categories = {
    "hello": "Hello",
    "basics": "Basics",
    "scenarios": "Scenarios",
    "actions": "Api",
    "cross": "Cross-service examples",
}
basics_title_abbrev = "Learn the basics"
entities = {
    "&AWS;": "AWS",
    "&aws_sec_sdk_use-federation-warning;": "",
    "&ASH;": "Security Hub",
    "&DAX;": "DynamoDB Accelerator",
    "&EC2long;": "Amazon Elastic Compute Cloud",
    "&ELB;": "Elastic Load Balancing",
    "&ELBlong;": "Elastic Load Balancing",
    "&GLUDCLong;": "AWS Glue Data Catalog",
    "&GLUDC;": "Data Catalog",
    "&IAM-user;": "IAM user",
    "&IAM-users;": "IAM users",
    "&kms-key;": "KMS key",
    "&kms-keys;": "KMS keys",
    "&S3long;": "Amazon Simple Storage Service",
    "&S3only;": "S3",
    "&SLN;": "Amazon States Language",
}
language = {
    "C++": {
        1: {
            "base_folder": "cpp",
            "service_folder": 'cpp/example_code/{{service["name"]}}',
            "sdk_api_ref": 'https://sdk.amazonaws.com/cpp/api/LATEST/aws-cpp-sdk-{{service["name"]}}/html/annotated.html',
        }
    },
    "Go": {
        2: {
            "base_folder": "gov2",
            "service_folder": 'gov2/{{service["name"]}}',
            "sdk_api_ref": 'https://pkg.go.dev/github.com/aws/aws-sdk-go-v2/service/{{service["name"]}}',
            "service_folder_overrides": {
                "cognito-identity-provider": "gov2/cognito",
            },
        },
    },
    "Java": {
        2: {
            "base_folder": "javav2",
            "service_folder": 'javav2/example_code/{{service["name"]}}',
            "sdk_api_ref": 'https://sdk.amazonaws.com/java/api/latest/software/amazon/awssdk/services/{{service["name"]}}/package-summary.html',
            "service_folder_overrides": {
                "s3-control": "javav2/example_code/s3/src/main/java/com/example/s3/batch",
                "s3-directory-buckets": "javav2/example_code/s3/src/main/java/com/example/s3/directorybucket",
                "medical-imaging": "javav2/example_code/medicalimaging",
            },
        },
    },
    "JavaScript": {
        3: {
            "base_folder": "javascriptv3",
            "service_folder": 'javascriptv3/example_code/{{service["name"]}}',
            "sdk_api_ref": 'https://docs.aws.amazon.com/AWSJavaScriptSDK/v3/latest/client/{{service["name"]}}',
        },
    },
    "Kotlin": {
        1: {
            "base_folder": "kotlin",
            "service_folder": 'kotlin/services/{{service["name"]}}',
            "sdk_api_ref": 'https://sdk.amazonaws.com/kotlin/api/latest/{{service["name"]}}/index.html',
        }
    },
    ".NET": {
        3: {
            "base_folder": "dotnetv3",
            "service_folder": 'dotnetv3/{{service["name"] | capitalize}}',
            "sdk_api_ref": 'https://docs.aws.amazon.com/sdkfornet/v3/apidocs/items/{{service["name"] | capitalize}}/N{{service["name"] | capitalize}}.html',
            "service_folder_overrides": {
                "acm": "dotnetv3/ACM",
                "aurora": "dotnetv3/Aurora",
                "auto-scaling": "dotnetv3/AutoScaling",
                "cloudformation": "dotnetv3/CloudFormation",
                "cloudwatch": "dotnetv3/CloudWatch",
                "cloudwatch-logs": "dotnetv3/CloudWatchLogs",
                "cognito-identity-provider": "dotnetv3/Cognito",
                "comprehend": "dotnetv3/Comprehend",
                "dynamodb": "dotnetv3/dynamodb",
                "ec2": "dotnetv3/EC2",
                "ecs": "dotnetv3/ECS",
                "eventbridge": "dotnetv3/EventBridge",
                "glacier": "dotnetv3/Glacier",
                "glue": "dotnetv3/Glue",
                "iam": "dotnetv3/IAM",
                "keyspaces": "dotnetv3/Keyspaces",
                "kinesis": "dotnetv3/Kinesis",
                "kms": "dotnetv3/KMS",
                "lambda": "dotnetv3/Lambda",
                "mediaconvert": "dotnetv3/MediaConvert",
                "organizations": "dotnetv3/Organizations",
                "polly": "dotnetv3/Polly",
                "rds": "dotnetv3/RDS",
                "rekognition": "dotnetv3/Rekognition",
                "route-53": "dotnetv3/Route53",
                "s3": "dotnetv3/S3",
                "sagemaker": "dotnetv3/SageMaker",
                "scheduler": "dotnetv3/EventBridge Scheduler",
                "secrets-manager": "dotnetv3/SecretsManager",
                "ses": "dotnetv3/SES",
                "sesv2": "dotnetv3/SESv2",
                "sns": "dotnetv3/SNS",
                "sqs": "dotnetv3/SQS",
                "sfn": "dotnetv3/StepFunctions",
                "sts": "dotnetv3/STS",
                "support": "dotnetv3/Support",
                "transcribe": "dotnetv3/Transcribe",
                "translate": "dotnetv3/Translate",
            },
        },
        4: {
            "base_folder": "dotnetv4",
            "service_folder": 'dotnetv4/{{service["name"] | capitalize}}',
            "sdk_api_ref": 'https://docs.aws.amazon.com/sdkfornet/v4/apidocs/items/{{service["name"] | capitalize}}/N{{service["name"] | capitalize}}.html',
            "service_folder_overrides": {
                "aurora": "dotnetv4/Aurora",
                "auto-scaling": "dotnetv4/AutoScaling",
                "cloudformation": "dotnetv4/CloudFormation",
                "cloudwatch": "dotnetv4/CloudWatch",
                "cloudwatch-logs": "dotnetv4/CloudWatchLogs",
                "cognito-identity-provider": "dotnetv4/Cognito",
                "ec2": "dotnetv4/EC2",
                "ecs": "dotnetv4/ECS",
            },
        }
    },
    "PHP": {
        3: {
            "base_folder": "php",
            "service_folder": 'php/example_code/{{service["name"]}}',
            "sdk_api_ref": 'https://docs.aws.amazon.com/aws-sdk-php/v3/api/namespace-Aws.{{service["name"] | capitalize}}.html',
            "service_folder_overrides": {
            "s3-directory-buckets": "php/example_code/s3/express",
            }
        }
    },
    "Python": {
        4: {
            "base_folder": "pythonv4",
            "service_folder": 'pythonv4/example_code/{{service["name"]}}',
            "sdk_api_ref": 'https://docs.aws.amazon.com/sdk-for-python/v4/reference/clients/{{service["name"]}}',
            "service_folder_overrides": {},
        },
        3: {
            "base_folder": "python",
            "service_folder": 'python/example_code/{{service["name"]}}',
            "sdk_api_ref": 'https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/{{service["name"]}}.html',
            "service_folder_overrides": {
                "cognito-identity-provider": "python/example_code/cognito",
                "config-service": "python/example_code/config",
                "device-farm": "python/example_code/devicefarm",
                "elastic-load-balancing-v2": "python/example_code/elastic-load-balancing",
                "secrets-manager": "python/example_code/secretsmanager",
                "dynamodb": "python/example_code/dynamodb",
            },
        }
    },
    "Ruby": {
        3: {
            "base_folder": "ruby",
            "service_folder": 'ruby/example_code/{{service["name"]}}',
            "sdk_api_ref": 'https://docs.aws.amazon.com/sdk-for-ruby/v3/api/Aws/{{service["name"] | capitalize}}.html',
            "service_folder_overrides": {
                "cognito-identity-provider": "ruby/example_code/cognito",
            },
        }
    },
    "Rust": {
        1: {
            "base_folder": "rustv1",
            "service_folder": 'rustv1/examples/{{service["name"]}}',
            "sdk_api_ref": '{% set name = service["name"] | replace("-","") -%}https://docs.rs/aws-sdk-{{name}}/latest/aws_sdk_{{name}}/',
            "service_folder_overrides": {
                "api-gateway": "rustv1/examples/apigateway",
                "apigatewaymanagementapi": "rustv1/examples/apigatewaymanagement",
                "application-auto-scaling": "rustv1/examples/applicationautoscaling",
                "cognito-identity-provider": "rustv1/examples/cognitoidentityprovider",
                "cognito-sync": "rustv1/examples/cognitosync",
                "rds-data": "rustv1/examples/rdsdata",
                "route-53": "rustv1/examples/route53",
                "secrets-manager": "rustv1/examples/secretsmanager",
                "sesv2": "rustv1/examples/ses",
                "ses": "rustv1/examples/_NONE_",
            },
        }
    },
    "SAP ABAP": {
        1: {
            "base_folder": "sap-abap",
            "service_folder": 'sap-abap/services/{{service["name"]}}',
            "sdk_api_ref": 'https://docs.aws.amazon.com/sdk-for-sap-abap/v1/api/latest/{{service["name"]}}/index.html',
            "service_folder_overrides": {
                "api-gateway": "sap-abap/services/agw",
                "auto-scaling": "sap-abap/services/asc",
                "bedrock-runtime": "sap-abap/services/bdr",
                "bedrock-agent-runtime": "sap-abap/services/bdz",
                "cloudfront": "sap-abap/services/fnt",
                "config-service": "sap-abap/services/cfs",
                "controltower": "sap-abap/services/ctt",
                "cognito-identity-provider": "sap-abap/services/cgp",
                "comprehend": "sap-abap/services/cpd",
                "cloudwatch": "sap-abap/services/cwt",
                "cloudwatch-logs": "sap-abap/services/cwl",
                "dynamodb": "sap-abap/services/dyn",
                "firehose": "sap-abap/services/frh",
                "glue": "sap-abap/services/glu",
                "healthlake": "sap-abap/services/hll",
                "iot-data-plane": "sap-abap/services/iop",
                "iotsitewise": "sap-abap/services/ios",
                "keyspaces": "sap-abap/services/kys",
                "kinesis": "sap-abap/services/kns",
                "lambda": "sap-abap/services/lmd",
                "medical-imaging": "sap-abap/services/mig",
                "organizations": "sap-abap/services/org",
                "pinpoint": "sap-abap/services/ppt",
                "pinpoint-sms-voice": "sap-abap/services/pps",
                "polly": "sap-abap/services/ply",
                # Our redshift code lives in two different directories so make sure to regenerate readmes in BOTH directories.
                # "redshift": "sap-abap/services/rsh",
                # "redshift": "sap-abap/services/rsd", 
                "rekognition": "sap-abap/services/rek",
                "route53-recovery-cluster": "sap-abap/services/r5v",
                "sagemaker": "sap-abap/services/sgm",
                "scheduler": "sap-abap/services/scd",
                "secrets-manager": "sap-abap/services/smr",
                "s3-control": "sap-abap/services/s3c",
                "sesv2": "sap-abap/services/se2",
                "textract": "sap-abap/services/tex",
                "transcribe": "sap-abap/services/tnb",
                "translate": "sap-abap/services/xl8",
            },
        }
    },
    "Swift": {
        1: {
            "base_folder": "swift",
            "service_folder": 'swift/example_code/{{service["name"]}}',
            "sdk_api_ref": '{% set name = service["name"] | replace("-","") -%}https://sdk.amazonaws.com/swift/api/aws{{name}}/latest/documentation/aws{{name}}',
            "service_folder_overrides": {
                "cognito-identity": "swift/example_code/cognito-identity",
                "dynamodb": "swift/example_code/dynamodb",
                "iam": "swift/example_code/iam",
                "s3": "swift/example_code/s3",
                "sts": "swift/example_code/sts"
            }

        }
    },
    "Bash": {
        2: {
            "base_folder": "aws-cli",
            "service_folder": 'aws-cli/bash-linux/{{service["name"]}}',
            "sdk_api_ref": 'https://awscli.amazonaws.com/v2/documentation/api/latest/reference/{{service["name"]}}/index.html',
        }
    },
}
