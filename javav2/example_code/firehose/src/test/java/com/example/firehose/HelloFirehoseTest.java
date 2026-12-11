// Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
// SPDX-License-Identifier: Apache-2.0

package com.example.firehose;

import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import software.amazon.awssdk.awscore.exception.AwsErrorDetails;
import software.amazon.awssdk.core.exception.SdkClientException;
import software.amazon.awssdk.services.firehose.FirehoseClient;
import software.amazon.awssdk.services.firehose.model.FirehoseException;
import software.amazon.awssdk.services.firehose.model.ListDeliveryStreamsRequest;
import software.amazon.awssdk.services.firehose.model.ListDeliveryStreamsResponse;

import java.io.ByteArrayOutputStream;
import java.io.PrintStream;
import java.nio.charset.StandardCharsets;
import java.util.List;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

@ExtendWith(MockitoExtension.class)
class HelloFirehoseTest {

    @Mock
    private FirehoseClient firehoseClient;

    private final ByteArrayOutputStream errors = new ByteArrayOutputStream();
    private final PrintStream err = new PrintStream(errors, true, StandardCharsets.UTF_8);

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

    @Test
    void run_reportsTheMissingPermissionOnceAndClosesTheClient() {
        var denied = FirehoseException.builder()
                .awsErrorDetails(AwsErrorDetails.builder().errorCode("AccessDeniedException").build())
                .message("Access denied").statusCode(403).build();
        when(firehoseClient.listDeliveryStreams(any(ListDeliveryStreamsRequest.class))).thenThrow(denied);

        assertEquals(1, HelloFirehose.run(() -> firehoseClient, err));
        assertEquals(List.of("Access denied. Check that your IAM policy allows firehose:ListDeliveryStreams."),
                errors.toString(StandardCharsets.UTF_8).lines().toList());
        verify(firehoseClient).close();
    }

    @Test
    void run_preservesOtherServiceErrors() {
        var failure = FirehoseException.builder().message("Service unavailable").build();
        when(firehoseClient.listDeliveryStreams(any(ListDeliveryStreamsRequest.class))).thenThrow(failure);

        assertEquals(1, HelloFirehose.run(() -> firehoseClient, err));
        assertEquals(List.of("Firehose could not list delivery streams: " + failure.getMessage()),
                errors.toString(StandardCharsets.UTF_8).lines().toList());
    }

    @Test
    void run_explainsClientConfigurationFailures() {
        int status = HelloFirehose.run(() -> {
            throw SdkClientException.create("Unable to load region");
        }, err);

        assertEquals(1, status);
        assertTrue(errors.toString(StandardCharsets.UTF_8)
                .contains("Check your AWS Region, credentials, and network connection."));
    }
}
