// Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
// SPDX-License-Identifier: Apache-2.0

package com.example.athena.basics;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import software.amazon.awssdk.services.athena.model.CreateNamedQueryResponse;
import software.amazon.awssdk.services.athena.model.Datum;
import software.amazon.awssdk.services.athena.model.GetQueryExecutionResponse;
import software.amazon.awssdk.services.athena.model.GetWorkGroupResponse;
import software.amazon.awssdk.services.athena.model.Row;
import software.amazon.awssdk.services.athena.model.StartQueryExecutionResponse;
import software.amazon.awssdk.services.athena.model.WorkGroup;
import software.amazon.awssdk.services.cloudformation.CloudFormationAsyncClient;
import software.amazon.awssdk.services.cloudformation.model.CloudFormationException;
import software.amazon.awssdk.services.cloudformation.model.CreateStackRequest;
import software.amazon.awssdk.services.cloudformation.model.CreateStackResponse;
import software.amazon.awssdk.services.cloudformation.model.DeleteStackRequest;
import software.amazon.awssdk.services.cloudformation.model.DescribeStacksRequest;
import software.amazon.awssdk.services.cloudformation.model.DescribeStacksResponse;
import software.amazon.awssdk.services.cloudformation.model.Output;
import software.amazon.awssdk.services.cloudformation.model.Stack;
import software.amazon.awssdk.services.cloudformation.model.StackStatus;
import software.amazon.awssdk.services.s3.S3AsyncClient;
import software.amazon.awssdk.services.s3.model.DeleteBucketRequest;
import software.amazon.awssdk.services.s3.model.DeleteObjectRequest;
import software.amazon.awssdk.services.s3.model.ListObjectsV2Request;
import software.amazon.awssdk.services.s3.model.ListObjectsV2Response;
import software.amazon.awssdk.services.s3.model.S3Object;

import java.util.List;
import java.util.UUID;
import java.util.concurrent.CompletionException;

/**
 * Amazon Athena Basics Scenario - demonstrates the core Athena operations.
 */
// snippet-start:[athena.java2.scenario.main]
public class AthenaScenario {
    private static final Logger logger = LoggerFactory.getLogger(AthenaScenario.class);

    public static void main(String[] args) {
        CloudFormationAsyncClient cfnClient = CloudFormationAsyncClient.builder().build();
        S3AsyncClient s3Client = S3AsyncClient.builder().build();
        try {
            run(cfnClient, s3Client, new AthenaActions());
        } finally {
            cfnClient.close();
            s3Client.close();
            AthenaActions.closeClient();
        }
    }

    /**
     * Runs the scenario with the given clients.
     *
     * <p>Cleanup deletes only the resources that this run created. A failure is logged,
     * cleanup runs, and then the original exception is rethrown, so a failed run never
     * reports success.</p>
     */
    public static void run(CloudFormationAsyncClient cfnClient, S3AsyncClient s3Client, AthenaActions actions) {
        String uniqueId = UUID.randomUUID().toString().substring(0, 8);
        String stackName = "athena-basics-" + uniqueId;
        String requestedBucketName = "athena-results-" + uniqueId;
        String workGroupName = "athena-basics-" + uniqueId;

        // Resources this run owns. Each value is set only after the service confirms
        // that the resource exists, and cleanup uses only these values.
        String stackId = null;
        String provisionedBucket = null;
        String namedQueryId = null;
        boolean workGroupCreated = false;

        try {
            // Setup: Create S3 bucket via CloudFormation
            logger.info("=== Amazon Athena Basics Scenario ===");
            logger.info("Setting up resources...");

            // The bucket name is generated from a UUID, so it contains only
            // characters that are safe to embed in the JSON template.
            String template = """
                {
                  "AWSTemplateFormatVersion": "2010-09-09",
                  "Resources": {
                    "AthenaBucket": {
                      "Type": "AWS::S3::Bucket",
                      "Properties": {
                        "BucketName": "%s"
                      }
                    }
                  },
                  "Outputs": {
                    "BucketName": {
                      "Value": {"Ref": "AthenaBucket"}
                    }
                  }
                }
                """.formatted(requestedBucketName);

            CreateStackResponse createResponse = cfnClient.createStack(CreateStackRequest.builder()
                .stackName(stackName)
                .templateBody(template)
                .build()).join();
            // Keep the stack ID. Cleanup deletes this exact stack, never one found by name.
            stackId = createResponse.stackId();

            logger.info("Creating CloudFormation stack: {}", stackName);
            Stack stack = waitForStack(cfnClient, stackId, StackStatus.CREATE_COMPLETE);
            // The bucket to use and later empty is the one that this stack reports.
            provisionedBucket = stack.outputs().stream()
                .filter(output -> "BucketName".equals(output.outputKey()))
                .map(Output::outputValue)
                .findFirst()
                .orElseThrow(() -> new IllegalStateException("The stack did not report a bucket name."));
            logger.info("Stack created successfully.");

            String s3OutputLocation = "s3://" + provisionedBucket + "/results/";

            // Step 1: Create a workgroup
            logger.info("\nStep 1: Creating workgroup '{}'...", workGroupName);
            actions.createWorkGroupAsync(workGroupName, "Athena Basics demo workgroup", s3OutputLocation).join();
            workGroupCreated = true;
            logger.info("Workgroup '{}' created.", workGroupName);

            // Step 2: Get workgroup details
            logger.info("\nStep 2: Getting workgroup details...");
            GetWorkGroupResponse getWgResponse = actions.getWorkGroupAsync(workGroupName).join();
            WorkGroup wg = getWgResponse.workGroup();
            logger.info("  Name: {}", wg.name());
            logger.info("  State: {}", wg.state());
            logger.info("  Description: {}", wg.description());
            logger.info("  Output location: {}", wg.configuration().resultConfiguration().outputLocation());

            // Step 3: Create a named query
            logger.info("\nStep 3: Creating a named query...");
            CreateNamedQueryResponse namedQueryResp = actions.createNamedQueryAsync(
                "sample-select-query",
                "A sample query that selects all records from a table",
                "default",
                "SELECT 1 AS test_column",
                workGroupName
            ).join();
            namedQueryId = namedQueryResp.namedQueryId();
            logger.info("Named query created with ID: {}", namedQueryId);

            // Step 4: Create a prepared statement
            // A statement name must start with a letter or underscore and can then contain
            // only letters, digits, underscores, '@' and ':'. Hyphens are not allowed.
            logger.info("\nStep 4: Creating a prepared statement...");
            actions.createPreparedStatementAsync(
                "sample_prepared_stmt",
                "SELECT ? AS greeting",
                workGroupName
            ).join();
            logger.info("Prepared statement created.");

            // Step 5: Start a query execution
            logger.info("\nStep 5: Starting query execution...");
            // This query selects literal values, so it doesn't need a database context.
            StartQueryExecutionResponse startResp = actions.startQueryExecutionAsync(
                "SELECT 1 AS id, 'Hello Athena' AS message",
                null,
                workGroupName
            ).join();
            String queryExecutionId = startResp.queryExecutionId();
            logger.info("Query execution started with ID: {}", queryExecutionId);

            // Step 6: Wait for query to complete
            logger.info("\nStep 6: Waiting for query to complete...");
            GetQueryExecutionResponse execResponse = actions.waitForQueryExecutionAsync(queryExecutionId).join();
            logger.info("Query completed with state: {}",
                execResponse.queryExecution().status().state());
            if (execResponse.queryExecution().statistics() != null) {
                logger.info("  Data scanned: {} bytes",
                    execResponse.queryExecution().statistics().dataScannedInBytes());
                logger.info("  Execution time: {} ms",
                    execResponse.queryExecution().statistics().engineExecutionTimeInMillis());
            }

            // Step 7: Get query results
            logger.info("\nStep 7: Getting query results...");
            List<Row> rows = actions.getQueryResultsAsync(queryExecutionId).join();
            if (!rows.isEmpty()) {
                // First row is the header
                Row header = rows.get(0);
                logger.info("Columns: {}", header.data().stream()
                    .map(Datum::varCharValue)
                    .reduce((a, b) -> a + ", " + b).orElse(""));
                for (int i = 1; i < rows.size(); i++) {
                    Row row = rows.get(i);
                    logger.info("Row {}: {}", i, row.data().stream()
                        .map(Datum::varCharValue)
                        .reduce((a, b) -> a + ", " + b).orElse(""));
                }
            }
            logger.info("Retrieved {} rows (including header).", rows.size());

            // Step 8: List query executions
            logger.info("\nStep 8: Listing query executions...");
            List<String> executionIds = actions.listQueryExecutionsAsync(workGroupName).join();
            logger.info("Found {} query execution(s).", executionIds.size());
            int displayCount = Math.min(5, executionIds.size());
            for (int i = 0; i < displayCount; i++) {
                logger.info("  Execution ID: {}", executionIds.get(i));
            }
            if (executionIds.size() > 5) {
                logger.info("  ... and {} more.", executionIds.size() - 5);
            }

        } catch (CompletionException e) {
            logger.error("Scenario failed: {}", e.getCause() != null ? e.getCause().getMessage() : e.getMessage());
            throw e;
        } catch (RuntimeException e) {
            logger.error("Scenario failed: {}", e.getMessage());
            throw e;
        } finally {
            // Cleanup: delete only what this run created, then let any failure propagate.
            logger.info("\n=== Cleaning up resources ===");

            if (namedQueryId != null) {
                try {
                    actions.deleteNamedQueryAsync(namedQueryId).join();
                    logger.info("Deleted named query: {}", namedQueryId);
                } catch (Exception e) {
                    logger.warn("Could not delete named query: {}", e.getMessage());
                }
            }

            if (workGroupCreated) {
                try {
                    actions.deleteWorkGroupAsync(workGroupName).join();
                    logger.info("Deleted workgroup: {}", workGroupName);
                } catch (Exception e) {
                    logger.warn("Could not delete workgroup: {}", e.getMessage());
                }
            }

            // Empty only the bucket that the stack reported, then delete the stack by ID.
            if (provisionedBucket != null) {
                emptyBucket(s3Client, provisionedBucket);
            }
            if (stackId != null) {
                try {
                    cfnClient.deleteStack(DeleteStackRequest.builder()
                        .stackName(stackId)
                        .build()).join();
                    logger.info("Deleting CloudFormation stack: {}", stackName);
                    waitForStackDeletion(cfnClient, stackId);
                    logger.info("Stack deleted.");
                } catch (Exception e) {
                    logger.warn("Could not delete stack: {}", e.getMessage());
                }
            }
        }

        // Reached only when every step succeeded.
        logger.info("\nAmazon Athena Basics scenario complete!");
        logger.info("Successfully demonstrated:");
        logger.info(" - Creating and inspecting a workgroup with S3 output");
        logger.info(" - Saving a named query for reuse");
        logger.info(" - Creating a prepared statement");
        logger.info(" - Running a SQL query and waiting for completion");
        logger.info(" - Retrieving paginated query results");
        logger.info(" - Listing paginated query execution history");
        logger.info(" - Cleaning up all resources");
    }

    private static Stack waitForStack(CloudFormationAsyncClient cfnClient, String stackName,
                                      StackStatus targetStatus) {
        int maxAttempts = 60;
        for (int i = 0; i < maxAttempts; i++) {
            try {
                DescribeStacksResponse resp = cfnClient.describeStacks(DescribeStacksRequest.builder()
                    .stackName(stackName)
                    .build()).join();
                if (!resp.stacks().isEmpty()) {
                    Stack stack = resp.stacks().get(0);
                    StackStatus status = stack.stackStatus();
                    if (status == targetStatus) {
                        return stack;
                    }
                    if (status.toString().endsWith("FAILED") || status.toString().endsWith("ROLLBACK_COMPLETE")) {
                        throw new RuntimeException("Stack reached status: " + status);
                    }
                }
                Thread.sleep(5000);
            } catch (InterruptedException e) {
                Thread.currentThread().interrupt();
                throw new RuntimeException(e);
            }
        }
        throw new RuntimeException("Timed out waiting for stack " + stackName);
    }

    private static void waitForStackDeletion(CloudFormationAsyncClient cfnClient, String stackName) {
        int maxAttempts = 60;
        for (int i = 0; i < maxAttempts; i++) {
            try {
                DescribeStacksResponse resp = cfnClient.describeStacks(DescribeStacksRequest.builder()
                    .stackName(stackName)
                    .build()).join();
                if (resp.stacks().isEmpty()) {
                    return;
                }
                StackStatus status = resp.stacks().get(0).stackStatus();
                if (status == StackStatus.DELETE_COMPLETE) {
                    return;
                }
                Thread.sleep(5000);
            } catch (CompletionException e) {
                // DescribeStacks returns a ValidationError when the stack no longer
                // exists, which means deletion is complete. Rethrow anything else.
                if (e.getCause() instanceof CloudFormationException cfnEx
                        && cfnEx.getMessage() != null
                        && cfnEx.getMessage().contains("does not exist")) {
                    return;
                }
                throw e;
            } catch (InterruptedException e) {
                Thread.currentThread().interrupt();
                throw new RuntimeException(e);
            }
        }
        throw new RuntimeException("Timed out waiting for stack " + stackName + " to be deleted");
    }

    private static void emptyBucket(S3AsyncClient s3Client, String bucketName) {
        try {
            ListObjectsV2Response listResp = s3Client.listObjectsV2(ListObjectsV2Request.builder()
                .bucket(bucketName)
                .build()).join();
            for (S3Object obj : listResp.contents()) {
                s3Client.deleteObject(DeleteObjectRequest.builder()
                    .bucket(bucketName)
                    .key(obj.key())
                    .build()).join();
            }
            // Handle additional pages
            String token = listResp.nextContinuationToken();
            while (token != null) {
                listResp = s3Client.listObjectsV2(ListObjectsV2Request.builder()
                    .bucket(bucketName)
                    .continuationToken(token)
                    .build()).join();
                for (S3Object obj : listResp.contents()) {
                    s3Client.deleteObject(DeleteObjectRequest.builder()
                        .bucket(bucketName)
                        .key(obj.key())
                        .build()).join();
                }
                token = listResp.nextContinuationToken();
            }
            s3Client.deleteBucket(DeleteBucketRequest.builder()
                .bucket(bucketName)
                .build()).join();
            logger.info("Emptied and deleted bucket: {}", bucketName);
        } catch (Exception e) {
            logger.warn("Could not empty/delete bucket {}: {}", bucketName, e.getMessage());
        }
    }
}
// snippet-end:[athena.java2.scenario.main]
