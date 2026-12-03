// Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
// SPDX-License-Identifier: Apache-2.0

import com.example.kinesis.basics.KinesisActions;
import org.junit.jupiter.api.Test;
import software.amazon.awssdk.services.kinesis.KinesisAsyncClient;
import software.amazon.awssdk.services.kinesis.model.ListShardsRequest;
import software.amazon.awssdk.services.kinesis.model.ListShardsResponse;
import software.amazon.awssdk.services.kinesis.model.ResourceInUseException;
import software.amazon.awssdk.services.kinesis.model.Shard;

import java.lang.reflect.Proxy;
import java.time.Duration;
import java.util.List;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.CompletionException;
import java.util.concurrent.atomic.AtomicInteger;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertInstanceOf;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * Unit tests for the ListShards retry in {@link KinesisActions}. A fake client
 * answers ListShards, so no AWS calls are made.
 */
class KinesisListShardsRetryTest {

    private static final int MAX_ATTEMPTS = 16;

    /**
     * Builds a fake client whose ListShards fails with ResourceInUseException for
     * the first {@code failures} calls and then returns one shard.
     */
    private static KinesisAsyncClient fakeClient(int failures, AtomicInteger calls) {
        return (KinesisAsyncClient) Proxy.newProxyInstance(
            KinesisAsyncClient.class.getClassLoader(),
            new Class<?>[]{KinesisAsyncClient.class},
            (proxy, method, args) -> {
                if (method.getName().equals("close")) {
                    return null;
                }
                if (method.getName().equals("listShards") && args[0] instanceof ListShardsRequest) {
                    if (calls.incrementAndGet() <= failures) {
                        return CompletableFuture.failedFuture(ResourceInUseException.builder()
                            .message("Stream is in state CREATING").build());
                    }
                    return CompletableFuture.completedFuture(ListShardsResponse.builder()
                        .shards(Shard.builder().shardId("shardId-000000000000").build())
                        .build());
                }
                throw new UnsupportedOperationException(method.getName());
            });
    }

    @Test
    void listShardsRetriesUntilTheStreamIsReady() {
        AtomicInteger calls = new AtomicInteger();
        try (KinesisActions actions = new KinesisActions(fakeClient(2, calls), Duration.ofMillis(1))) {
            List<Shard> shards = actions.listShardsAsync("test-stream").join();

            assertEquals(1, shards.size());
            assertEquals(3, calls.get(), "Two failed attempts and then one successful attempt are expected.");
        }
    }

    @Test
    void listShardsGivesUpAfterTheRetryLimit() {
        AtomicInteger calls = new AtomicInteger();
        try (KinesisActions actions = new KinesisActions(fakeClient(Integer.MAX_VALUE, calls),
            Duration.ofMillis(1))) {
            CompletionException thrown = assertThrows(CompletionException.class,
                () -> actions.listShardsAsync("test-stream").join());

            assertInstanceOf(ResourceInUseException.class, thrown.getCause());
            assertTrue(thrown.getMessage().contains("still being created"), thrown.getMessage());
            assertEquals(MAX_ATTEMPTS, calls.get(), "The retry limit should cap the number of attempts.");
        }
    }
}
