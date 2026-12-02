// Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
// SPDX-License-Identifier: Apache-2.0

import com.example.athena.basics.AthenaActions;
import com.example.athena.basics.AthenaScenario;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.Test;
import software.amazon.awssdk.services.athena.AthenaAsyncClient;
import software.amazon.awssdk.services.athena.model.CreateNamedQueryRequest;
import software.amazon.awssdk.services.athena.model.CreateNamedQueryResponse;
import software.amazon.awssdk.services.athena.model.CreatePreparedStatementRequest;
import software.amazon.awssdk.services.athena.model.CreatePreparedStatementResponse;
import software.amazon.awssdk.services.athena.model.CreateWorkGroupResponse;
import software.amazon.awssdk.services.athena.model.Datum;
import software.amazon.awssdk.services.athena.model.DeleteNamedQueryResponse;
import software.amazon.awssdk.services.athena.model.DeleteWorkGroupResponse;
import software.amazon.awssdk.services.athena.model.GetQueryExecutionResponse;
import software.amazon.awssdk.services.athena.model.GetQueryResultsResponse;
import software.amazon.awssdk.services.athena.model.GetWorkGroupRequest;
import software.amazon.awssdk.services.athena.model.GetWorkGroupResponse;
import software.amazon.awssdk.services.athena.model.InvalidRequestException;
import software.amazon.awssdk.services.athena.model.ListQueryExecutionsResponse;
import software.amazon.awssdk.services.athena.model.QueryExecution;
import software.amazon.awssdk.services.athena.model.QueryExecutionState;
import software.amazon.awssdk.services.athena.model.QueryExecutionStatistics;
import software.amazon.awssdk.services.athena.model.QueryExecutionStatus;
import software.amazon.awssdk.services.athena.model.ResultConfiguration;
import software.amazon.awssdk.services.athena.model.ResultSet;
import software.amazon.awssdk.services.athena.model.Row;
import software.amazon.awssdk.services.athena.model.StartQueryExecutionResponse;
import software.amazon.awssdk.services.athena.model.WorkGroup;
import software.amazon.awssdk.services.athena.model.WorkGroupConfiguration;
import software.amazon.awssdk.services.athena.model.WorkGroupState;
import software.amazon.awssdk.services.cloudformation.CloudFormationAsyncClient;
import software.amazon.awssdk.services.cloudformation.model.AlreadyExistsException;
import software.amazon.awssdk.services.cloudformation.model.CreateStackRequest;
import software.amazon.awssdk.services.cloudformation.model.CreateStackResponse;
import software.amazon.awssdk.services.cloudformation.model.DeleteStackResponse;
import software.amazon.awssdk.services.cloudformation.model.DescribeStacksResponse;
import software.amazon.awssdk.services.cloudformation.model.Output;
import software.amazon.awssdk.services.cloudformation.model.Stack;
import software.amazon.awssdk.services.cloudformation.model.StackStatus;
import software.amazon.awssdk.services.s3.S3AsyncClient;
import software.amazon.awssdk.services.s3.model.DeleteBucketResponse;
import software.amazon.awssdk.services.s3.model.ListObjectsV2Response;

import java.lang.reflect.InvocationHandler;
import java.lang.reflect.Proxy;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.CompletionException;
import java.util.function.BiFunction;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertInstanceOf;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * Unit tests for AthenaScenario.run using fake clients. No AWS calls are made.
 *
 * <p>The SDK client operations are default methods that throw
 * UnsupportedOperationException, so each fake answers only the operations the scenario
 * uses and falls back to the interface's own default methods (such as the paginators)
 * for everything else.</p>
 */
class AthenaScenarioTest {

    /** The Athena API's rule for a prepared statement name. */
    private static final Pattern STATEMENT_NAME = Pattern.compile("[a-zA-Z_][a-zA-Z0-9_@:]{1,256}");
    private static final Object UNHANDLED = new Object();

    private final List<String> calls = Collections.synchronizedList(new ArrayList<>());
    private final List<String> statementNames = new ArrayList<>();

    private boolean rejectStackCreation;
    private boolean failQueryStart;
    private boolean stackDeleted;
    private String bucketInTemplate;

    @AfterEach
    void tearDown() {
        AthenaActions.setAsyncClient(null);
    }

    @Test
    void aSuccessfulRunCompletesEveryStepAndDeletesWhatItCreated() {
        runScenario();

        // The prepared statement name that the scenario uses must be one the API accepts.
        assertEquals(1, statementNames.size());
        assertTrue(STATEMENT_NAME.matcher(statementNames.get(0)).matches(), statementNames.get(0));

        for (String call : List.of("CloudFormationAsyncClient.createStack", "AthenaAsyncClient.createWorkGroup",
                "AthenaAsyncClient.getWorkGroup", "AthenaAsyncClient.createNamedQuery",
                "AthenaAsyncClient.createPreparedStatement", "AthenaAsyncClient.startQueryExecution",
                "AthenaAsyncClient.getQueryExecution", "AthenaAsyncClient.getQueryResults",
                "AthenaAsyncClient.listQueryExecutions", "AthenaAsyncClient.deleteNamedQuery",
                "AthenaAsyncClient.deleteWorkGroup", "S3AsyncClient.deleteBucket",
                "CloudFormationAsyncClient.deleteStack")) {
            assertTrue(calls.contains(call), "missing call: " + call);
        }
    }

    @Test
    void aRejectedStackCreationMakesNoDestructiveCalls() {
        rejectStackCreation = true;

        CompletionException thrown = assertThrows(CompletionException.class, this::runScenario);
        assertInstanceOf(AlreadyExistsException.class, thrown.getCause());

        // Nothing was created, so cleanup must not touch any stack, bucket or workgroup.
        for (String call : calls) {
            assertFalse(call.contains("delete"), "unexpected destructive call: " + call);
            assertFalse(call.contains("listObjects"), "unexpected bucket access: " + call);
        }
        assertEquals(List.of("CloudFormationAsyncClient.createStack"), calls);
    }

    @Test
    void aFailedStepIsRethrownAfterCleaningUpOnlyWhatWasCreated() {
        failQueryStart = true;

        CompletionException thrown = assertThrows(CompletionException.class, this::runScenario);
        assertInstanceOf(InvalidRequestException.class, thrown.getCause());

        // Cleanup ran for the resources that exist...
        for (String call : List.of("AthenaAsyncClient.deleteNamedQuery", "AthenaAsyncClient.deleteWorkGroup",
                "S3AsyncClient.deleteBucket", "CloudFormationAsyncClient.deleteStack")) {
            assertTrue(calls.contains(call), "missing cleanup call: " + call);
        }
        // ...and the steps after the failure never ran.
        assertFalse(calls.contains("AthenaAsyncClient.getQueryResults"));
    }

    private void runScenario() {
        AthenaActions.setAsyncClient(fakeAthena());
        AthenaScenario.run(fakeCloudFormation(), fakeS3(), new AthenaActions());
    }

    // ---- Fake clients -------------------------------------------------------------------

    @SuppressWarnings("unchecked")
    private <T> T fake(Class<T> type, BiFunction<String, Object[], Object> handler) {
        InvocationHandler invocationHandler = (proxy, method, args) -> {
            Object result = handler.apply(method.getName(), args == null ? new Object[0] : args);
            if (result != UNHANDLED) {
                calls.add(type.getSimpleName() + "." + method.getName());
                return result;
            }
            if (method.isDefault()) {
                // For example a paginator, which calls the operation method on this fake.
                return InvocationHandler.invokeDefault(proxy, method, args);
            }
            throw new UnsupportedOperationException(method.getName());
        };
        return (T) Proxy.newProxyInstance(type.getClassLoader(), new Class<?>[] {type}, invocationHandler);
    }

    private CloudFormationAsyncClient fakeCloudFormation() {
        return fake(CloudFormationAsyncClient.class, (name, args) -> {
            switch (name) {
                case "createStack": {
                    if (rejectStackCreation) {
                        return CompletableFuture.failedFuture(AlreadyExistsException.builder()
                            .message("Stack already exists").build());
                    }
                    String body = ((CreateStackRequest) args[0]).templateBody();
                    Matcher matcher = Pattern.compile("\"BucketName\": \"([^\"]+)\"").matcher(body);
                    assertTrue(matcher.find(), "the template names a bucket");
                    bucketInTemplate = matcher.group(1);
                    return CompletableFuture.completedFuture(CreateStackResponse.builder()
                        .stackId("arn:aws:cloudformation:us-east-1:111122223333:stack/athena/id-1").build());
                }
                case "describeStacks": {
                    Stack stack = Stack.builder()
                        .stackStatus(stackDeleted ? StackStatus.DELETE_COMPLETE : StackStatus.CREATE_COMPLETE)
                        .outputs(Output.builder().outputKey("BucketName").outputValue(bucketInTemplate).build())
                        .build();
                    return CompletableFuture.completedFuture(DescribeStacksResponse.builder().stacks(stack).build());
                }
                case "deleteStack":
                    stackDeleted = true;
                    return CompletableFuture.completedFuture(DeleteStackResponse.builder().build());
                case "close":
                    return null;
                default:
                    return UNHANDLED;
            }
        });
    }

    private S3AsyncClient fakeS3() {
        return fake(S3AsyncClient.class, (name, args) -> {
            switch (name) {
                case "listObjectsV2":
                    return CompletableFuture.completedFuture(ListObjectsV2Response.builder().build());
                case "deleteBucket":
                    return CompletableFuture.completedFuture(DeleteBucketResponse.builder().build());
                case "close":
                    return null;
                default:
                    return UNHANDLED;
            }
        });
    }

    private AthenaAsyncClient fakeAthena() {
        return fake(AthenaAsyncClient.class, (name, args) -> {
            switch (name) {
                case "createWorkGroup":
                    return CompletableFuture.completedFuture(CreateWorkGroupResponse.builder().build());
                case "getWorkGroup": {
                    String workGroup = ((GetWorkGroupRequest) args[0]).workGroup();
                    return CompletableFuture.completedFuture(GetWorkGroupResponse.builder()
                        .workGroup(WorkGroup.builder()
                            .name(workGroup)
                            .state(WorkGroupState.ENABLED)
                            .description("demo")
                            .configuration(WorkGroupConfiguration.builder()
                                .resultConfiguration(ResultConfiguration.builder()
                                    .outputLocation("s3://" + bucketInTemplate + "/results/").build())
                                .build())
                            .build())
                        .build());
                }
                case "createNamedQuery":
                    assertTrue(((CreateNamedQueryRequest) args[0]).name().length() > 0);
                    return CompletableFuture.completedFuture(
                        CreateNamedQueryResponse.builder().namedQueryId("nq-1").build());
                case "createPreparedStatement": {
                    String statementName = ((CreatePreparedStatementRequest) args[0]).statementName();
                    statementNames.add(statementName);
                    if (!STATEMENT_NAME.matcher(statementName).matches()) {
                        // What the service does with a name that breaks the pattern.
                        return CompletableFuture.failedFuture(InvalidRequestException.builder()
                            .message("Invalid statement name: " + statementName).build());
                    }
                    return CompletableFuture.completedFuture(CreatePreparedStatementResponse.builder().build());
                }
                case "startQueryExecution":
                    if (failQueryStart) {
                        return CompletableFuture.failedFuture(InvalidRequestException.builder()
                            .message("Query could not be started").build());
                    }
                    return CompletableFuture.completedFuture(
                        StartQueryExecutionResponse.builder().queryExecutionId("qe-1").build());
                case "getQueryExecution":
                    return CompletableFuture.completedFuture(GetQueryExecutionResponse.builder()
                        .queryExecution(QueryExecution.builder()
                            .status(QueryExecutionStatus.builder().state(QueryExecutionState.SUCCEEDED).build())
                            .statistics(QueryExecutionStatistics.builder()
                                .dataScannedInBytes(0L).engineExecutionTimeInMillis(1L).build())
                            .build())
                        .build());
                case "getQueryResults":
                    return CompletableFuture.completedFuture(GetQueryResultsResponse.builder()
                        .resultSet(ResultSet.builder()
                            .rows(row("id", "message"), row("1", "Hello Athena"))
                            .build())
                        .build());
                case "listQueryExecutions":
                    return CompletableFuture.completedFuture(
                        ListQueryExecutionsResponse.builder().queryExecutionIds("qe-1").build());
                case "deleteNamedQuery":
                    return CompletableFuture.completedFuture(DeleteNamedQueryResponse.builder().build());
                case "deleteWorkGroup":
                    return CompletableFuture.completedFuture(DeleteWorkGroupResponse.builder().build());
                case "close":
                    return null;
                default:
                    return UNHANDLED;
            }
        });
    }

    private static Row row(String... values) {
        List<Datum> data = new ArrayList<>();
        for (String value : values) {
            data.add(Datum.builder().varCharValue(value).build());
        }
        return Row.builder().data(data).build();
    }
}
