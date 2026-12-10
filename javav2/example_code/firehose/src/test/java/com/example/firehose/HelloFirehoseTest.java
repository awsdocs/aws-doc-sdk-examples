// Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
// SPDX-License-Identifier: Apache-2.0

package com.example.firehose;

import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import software.amazon.awssdk.services.firehose.FirehoseClient;
import software.amazon.awssdk.services.firehose.model.FirehoseException;
import software.amazon.awssdk.services.firehose.model.ListDeliveryStreamsRequest;
import software.amazon.awssdk.services.firehose.model.ListDeliveryStreamsResponse;

import java.util.List;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.when;

@ExtendWith(MockitoExtension.class)
class HelloFirehoseTest {

    @Mock
    private FirehoseClient firehoseClient;

    @Test
    void listDeliveryStreams_returnsStreamNames() {
        ListDeliveryStreamsResponse response = ListDeliveryStreamsResponse.builder()
                .deliveryStreamNames("stream-alpha", "stream-beta", "stream-gamma")
                .hasMoreDeliveryStreams(false)
                .build();

        when(firehoseClient.listDeliveryStreams(any(ListDeliveryStreamsRequest.class)))
                .thenReturn(response);

        List<String> result = HelloFirehose.listDeliveryStreams(firehoseClient);

        assertEquals(3, result.size());
        assertEquals("stream-alpha", result.get(0));
        assertEquals("stream-beta", result.get(1));
        assertEquals("stream-gamma", result.get(2));
    }

    @Test
    void listDeliveryStreams_emptyList() {
        ListDeliveryStreamsResponse response = ListDeliveryStreamsResponse.builder()
                .deliveryStreamNames(List.of())
                .hasMoreDeliveryStreams(false)
                .build();

        when(firehoseClient.listDeliveryStreams(any(ListDeliveryStreamsRequest.class)))
                .thenReturn(response);

        List<String> result = HelloFirehose.listDeliveryStreams(firehoseClient);

        assertTrue(result.isEmpty());
    }

    @Test
    void listDeliveryStreams_hasMoreStreams() {
        ListDeliveryStreamsResponse response = ListDeliveryStreamsResponse.builder()
                .deliveryStreamNames("stream-one")
                .hasMoreDeliveryStreams(true)
                .build();

        when(firehoseClient.listDeliveryStreams(any(ListDeliveryStreamsRequest.class)))
                .thenReturn(response);

        List<String> result = HelloFirehose.listDeliveryStreams(firehoseClient);

        assertEquals(1, result.size());
        assertEquals("stream-one", result.get(0));
    }

    @Test
    void listDeliveryStreams_throwsFirehoseException() {
        when(firehoseClient.listDeliveryStreams(any(ListDeliveryStreamsRequest.class)))
                .thenThrow(FirehoseException.builder()
                        .message("Access denied")
                        .build());

        assertThrows(FirehoseException.class,
                () -> HelloFirehose.listDeliveryStreams(firehoseClient));
    }
}
