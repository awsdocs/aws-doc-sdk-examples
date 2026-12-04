// Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
// SPDX-License-Identifier: Apache-2.0

import com.example.kinesis.basics.KinesisActions;
import com.example.kinesis.basics.KinesisScenario;
import org.junit.jupiter.api.Test;
import software.amazon.awssdk.services.kinesis.model.AddTagsToStreamResponse;
import software.amazon.awssdk.services.kinesis.model.Consumer;
import software.amazon.awssdk.services.kinesis.model.ConsumerDescription;
import software.amazon.awssdk.services.kinesis.model.ConsumerStatus;
import software.amazon.awssdk.services.kinesis.model.CreateStreamResponse;
import software.amazon.awssdk.services.kinesis.model.DeleteStreamResponse;
import software.amazon.awssdk.services.kinesis.model.DeregisterStreamConsumerResponse;
import software.amazon.awssdk.services.kinesis.model.DescribeStreamResponse;
import software.amazon.awssdk.services.kinesis.model.EncryptionType;
import software.amazon.awssdk.services.kinesis.model.GetRecordsResponse;
import software.amazon.awssdk.services.kinesis.model.HashKeyRange;
import software.amazon.awssdk.services.kinesis.model.PutRecordsRequestEntry;
import software.amazon.awssdk.services.kinesis.model.PutRecordsResponse;
import software.amazon.awssdk.services.kinesis.model.PutRecordsResultEntry;
import software.amazon.awssdk.services.kinesis.model.Record;
import software.amazon.awssdk.services.kinesis.model.RemoveTagsFromStreamResponse;
import software.amazon.awssdk.services.kinesis.model.ResourceNotFoundException;
import software.amazon.awssdk.services.kinesis.model.SequenceNumberRange;
import software.amazon.awssdk.services.kinesis.model.Shard;
import software.amazon.awssdk.services.kinesis.model.ShardIteratorType;
import software.amazon.awssdk.services.kinesis.model.StreamDescriptionSummary;
import software.amazon.awssdk.services.kinesis.model.StreamMode;
import software.amazon.awssdk.services.kinesis.model.StreamModeDetails;
import software.amazon.awssdk.services.kinesis.model.StreamStatus;
import software.amazon.awssdk.services.kinesis.model.StreamSummary;
import software.amazon.awssdk.services.kinesis.model.Tag;

import java.time.Duration;
import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.CompletionException;

import static org.junit.jupiter.api.Assertions.assertDoesNotThrow;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * Offline tests for the failure handling in {@link KinesisScenario}. A stub
 * subclass of {@link KinesisActions} answers every call, so no AWS calls are made.
 */
class KinesisScenarioTest {

    private static class StubActions extends KinesisActions {
        int failedPutEntries = 0;
        boolean omitStreamMode = false;
        RuntimeException deleteStreamError;
        RuntimeException deregisterError;
        int getRecordsCalls = 0;
        int deleteStreamCalls = 0;
        final List<String> recordsServed = new ArrayList<>();

        StubActions() {
            super(null, Duration.ofMillis(1));
        }

        private static <T> CompletableFuture<T> failed(Throwable t) {
            return CompletableFuture.failedFuture(t);
        }

        @Override
        public CompletableFuture<CreateStreamResponse> createStreamAsync(String name, int shards) {
            return CompletableFuture.completedFuture(CreateStreamResponse.builder().build());
        }

        @Override
        public CompletableFuture<software.amazon.awssdk.core.waiters.WaiterResponse<DescribeStreamResponse>>
        waitForStreamActiveAsync(String name) {
            return CompletableFuture.completedFuture(null);
        }

        @Override
        public CompletableFuture<List<StreamSummary>> listStreamsAsync() {
            StreamSummary.Builder withMode = StreamSummary.builder().streamName("a")
                .streamStatus(StreamStatus.ACTIVE)
                .streamModeDetails(StreamModeDetails.builder().streamMode(StreamMode.PROVISIONED).build());
            StreamSummary.Builder noMode = StreamSummary.builder().streamName("b")
                .streamStatus(StreamStatus.ACTIVE);
            return CompletableFuture.completedFuture(List.of(
                omitStreamMode ? noMode.build() : withMode.build(), withMode.streamName("c").build()));
        }

        @Override
        public CompletableFuture<StreamDescriptionSummary> describeStreamSummaryAsync(String name) {
            StreamDescriptionSummary.Builder b = StreamDescriptionSummary.builder().streamName(name)
                .streamARN("arn:aws:kinesis:us-east-1:111122223333:stream/" + name)
                .streamStatus(StreamStatus.ACTIVE).retentionPeriodHours(24).openShardCount(1)
                .encryptionType(EncryptionType.NONE);
            if (!omitStreamMode) {
                b.streamModeDetails(StreamModeDetails.builder().streamMode(StreamMode.PROVISIONED).build());
            }
            return CompletableFuture.completedFuture(b.build());
        }

        @Override
        public CompletableFuture<List<Shard>> listShardsAsync(String name) {
            return CompletableFuture.completedFuture(List.of(Shard.builder().shardId("shardId-0")
                .hashKeyRange(HashKeyRange.builder().startingHashKey("0").endingHashKey("9").build())
                .sequenceNumberRange(SequenceNumberRange.builder().startingSequenceNumber("1").build())
                .build()));
        }

        @Override
        public CompletableFuture<PutRecordsResponse> putRecordsAsync(String name,
                                                                    List<PutRecordsRequestEntry> entries) {
            List<PutRecordsResultEntry> results = new ArrayList<>();
            for (int i = 0; i < entries.size(); i++) {
                if (i < failedPutEntries) {
                    results.add(PutRecordsResultEntry.builder().errorCode("ProvisionedThroughputExceededException")
                        .errorMessage("slow down").build());
                } else {
                    results.add(PutRecordsResultEntry.builder().shardId("shardId-0")
                        .sequenceNumber("seq" + i).build());
                }
            }
            return CompletableFuture.completedFuture(PutRecordsResponse.builder()
                .failedRecordCount(failedPutEntries).records(results).build());
        }

        @Override
        public CompletableFuture<String> getShardIteratorAsync(String n, String s, ShardIteratorType t) {
            return CompletableFuture.completedFuture("iter");
        }

        @Override
        public CompletableFuture<GetRecordsResponse> getRecordsAsync(String iterator, int limit) {
            getRecordsCalls++;
            List<Record> records = new ArrayList<>();
            for (int i = 0; i < 5 - failedPutEntries; i++) {
                records.add(Record.builder().data(software.amazon.awssdk.core.SdkBytes.fromUtf8String("r" + i))
                    .build());
            }
            recordsServed.add("served " + records.size());
            return CompletableFuture.completedFuture(GetRecordsResponse.builder().records(records)
                .nextShardIterator("iter").build());
        }

        @Override
        public CompletableFuture<AddTagsToStreamResponse> addTagsToStreamAsync(String n,
                                                                               java.util.Map<String, String> t) {
            return CompletableFuture.completedFuture(AddTagsToStreamResponse.builder().build());
        }

        @Override
        public CompletableFuture<List<Tag>> listTagsForStreamAsync(String n) {
            return CompletableFuture.completedFuture(List.of(Tag.builder().key("k").value("v").build()));
        }

        @Override
        public CompletableFuture<RemoveTagsFromStreamResponse> removeTagsFromStreamAsync(String n, List<String> k) {
            return CompletableFuture.completedFuture(RemoveTagsFromStreamResponse.builder().build());
        }

        @Override
        public CompletableFuture<Consumer> registerStreamConsumerAsync(String arn, String name) {
            return CompletableFuture.completedFuture(Consumer.builder().consumerName(name)
                .consumerARN("arn:consumer").consumerStatus(ConsumerStatus.CREATING).build());
        }

        @Override
        public CompletableFuture<ConsumerDescription> describeStreamConsumerAsync(String arn) {
            return CompletableFuture.completedFuture(ConsumerDescription.builder()
                .consumerStatus(ConsumerStatus.ACTIVE).build());
        }

        @Override
        public CompletableFuture<DeregisterStreamConsumerResponse> deregisterStreamConsumerAsync(String arn) {
            if (deregisterError != null) {
                return failed(deregisterError);
            }
            return CompletableFuture.completedFuture(DeregisterStreamConsumerResponse.builder().build());
        }

        @Override
        public CompletableFuture<DeleteStreamResponse> deleteStreamAsync(String name) {
            deleteStreamCalls++;
            if (deleteStreamError != null) {
                return failed(deleteStreamError);
            }
            return CompletableFuture.completedFuture(DeleteStreamResponse.builder().build());
        }

        @Override
        public CompletableFuture<software.amazon.awssdk.core.waiters.WaiterResponse<DescribeStreamResponse>>
        waitForStreamDeletedAsync(String name) {
            return CompletableFuture.completedFuture(null);
        }
    }

    private static String allMessages(Throwable t) {
        StringBuilder sb = new StringBuilder(String.valueOf(t.getMessage()));
        for (Throwable s : t.getSuppressed()) {
            sb.append(" | ").append(allMessages(s));
        }
        return sb.toString();
    }

    @Test
    void happyPathCompletes() {
        StubActions actions = new StubActions();
        assertDoesNotThrow(() -> KinesisScenario.runScenario(actions));
        assertEquals(1, actions.deleteStreamCalls);
    }

    @Test
    void streamWithoutModeDoesNotThrow() {
        StubActions actions = new StubActions();
        actions.omitStreamMode = true;
        assertDoesNotThrow(() -> KinesisScenario.runScenario(actions));
    }

    @Test
    void partialPutReadsBackOnlyAcceptedRecords() {
        StubActions actions = new StubActions();
        actions.failedPutEntries = 1;
        assertDoesNotThrow(() -> KinesisScenario.runScenario(actions));
        assertEquals(1, actions.getRecordsCalls, "Should stop polling after the 4 accepted records.");
    }

    @Test
    void allRecordsRejectedFailsAfterCleanup() {
        StubActions actions = new StubActions();
        actions.failedPutEntries = 5;
        IllegalStateException e = assertThrows(IllegalStateException.class,
            () -> KinesisScenario.runScenario(actions));
        assertTrue(e.getMessage().contains("rejected all 5"), e.getMessage());
        assertEquals(0, actions.getRecordsCalls);
        assertEquals(1, actions.deleteStreamCalls, "Cleanup must still delete the stream.");
    }

    @Test
    void streamAlreadyGoneIsNotReportedAsLeftover() {
        StubActions actions = new StubActions();
        actions.deleteStreamError = ResourceNotFoundException.builder().message("not found").build();
        assertDoesNotThrow(() -> KinesisScenario.runScenario(actions));
    }

    @Test
    void failedStreamDeleteNamesTheStream() {
        StubActions actions = new StubActions();
        actions.deleteStreamError = new CompletionException(new RuntimeException("denied"));
        RuntimeException e = assertThrows(RuntimeException.class, () -> KinesisScenario.runScenario(actions));
        assertTrue(allMessages(e).contains("Cleanup was incomplete"), allMessages(e));
        assertTrue(allMessages(e).contains("stream sdk-example-stream-"), allMessages(e));
    }

    @Test
    void failedStreamDeleteKeepsOriginalScenarioError() {
        StubActions actions = new StubActions();
        actions.failedPutEntries = 5;
        actions.deleteStreamError = new CompletionException(new RuntimeException("denied"));
        IllegalStateException e = assertThrows(IllegalStateException.class,
            () -> KinesisScenario.runScenario(actions));
        assertTrue(e.getMessage().contains("rejected all 5"), e.getMessage());
        assertTrue(allMessages(e).contains("Cleanup was incomplete"), allMessages(e));
    }

    @Test
    void deregisterFailureWithStreamDeletedStillReachesCallerButIsNotListed() {
        StubActions actions = new StubActions();
        actions.deregisterError = new RuntimeException("deregister denied");
        RuntimeException e = assertThrows(RuntimeException.class, () -> KinesisScenario.runScenario(actions));
        assertTrue(allMessages(e).contains("deregister denied"), allMessages(e));
        assertFalse(allMessages(e).contains("Cleanup was incomplete"), allMessages(e));
        assertFalse(allMessages(e).contains("arn:consumer"), allMessages(e));
    }

    @Test
    void deregisterFailureWithStreamDeleteFailureListsBoth() {
        StubActions actions = new StubActions();
        actions.deregisterError = new RuntimeException("deregister denied");
        actions.deleteStreamError = new CompletionException(new RuntimeException("denied"));
        RuntimeException e = assertThrows(RuntimeException.class, () -> KinesisScenario.runScenario(actions));
        assertTrue(allMessages(e).contains("consumer arn:consumer"), allMessages(e));
        assertTrue(allMessages(e).contains("stream sdk-example-stream-"), allMessages(e));
    }
}
