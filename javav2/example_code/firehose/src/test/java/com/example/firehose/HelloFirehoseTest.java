// Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
// SPDX-License-Identifier: Apache-2.0

package com.example.firehose;

import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.junit.jupiter.api.parallel.ResourceLock;
import org.junit.jupiter.api.parallel.Resources;
import org.mockito.Mock;
import org.mockito.MockedStatic;
import org.mockito.junit.jupiter.MockitoExtension;
import software.amazon.awssdk.awscore.exception.AwsErrorDetails;
import software.amazon.awssdk.core.exception.SdkClientException;
import software.amazon.awssdk.services.firehose.FirehoseClient;
import software.amazon.awssdk.services.firehose.model.FirehoseException;
import software.amazon.awssdk.services.firehose.model.ListDeliveryStreamsResponse;

import java.io.ByteArrayOutputStream;
import java.io.PrintStream;
import java.nio.charset.StandardCharsets;
import java.util.List;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

@ExtendWith(MockitoExtension.class)
@ResourceLock(Resources.SYSTEM_OUT)
@ResourceLock(Resources.SYSTEM_ERR)
class HelloFirehoseTest {
    @Mock
    private MockedStatic<FirehoseClient> clientFactory;
    @Mock
    private FirehoseClient firehoseClient;

    private PrintStream originalOut;
    private PrintStream originalErr;
    private final ByteArrayOutputStream output = new ByteArrayOutputStream();
    private final ByteArrayOutputStream errors = new ByteArrayOutputStream();

    @BeforeEach
    void captureOutput() {
        originalOut = System.out;
        originalErr = System.err;
        System.setOut(new PrintStream(output, true, StandardCharsets.UTF_8));
        System.setErr(new PrintStream(errors, true, StandardCharsets.UTF_8));
    }

    @AfterEach
    void restoreOutput() {
        System.setOut(originalOut);
        System.setErr(originalErr);
    }

    @Test
    void printsStreamNamesInOrder() {
        clientFactory.when(FirehoseClient::create).thenReturn(firehoseClient);
        when(firehoseClient.listDeliveryStreams()).thenReturn(ListDeliveryStreamsResponse.builder()
                .deliveryStreamNames("stream-alpha", "stream-beta").hasMoreDeliveryStreams(false).build());

        assertEquals(0, HelloFirehose.listDeliveryStreams());
        assertEquals(List.of("Hello, Amazon Data Firehose! Here are your delivery streams:",
                "  - stream-alpha", "  - stream-beta"), output.toString(StandardCharsets.UTF_8).lines().toList());
        verify(firehoseClient).close();
    }

    @Test
    void explainsAnEmptyList() {
        clientFactory.when(FirehoseClient::create).thenReturn(firehoseClient);
        when(firehoseClient.listDeliveryStreams()).thenReturn(ListDeliveryStreamsResponse.builder()
                .deliveryStreamNames(List.of()).hasMoreDeliveryStreams(false).build());

        assertEquals(0, HelloFirehose.listDeliveryStreams());
        assertEquals(List.of("No Firehose delivery streams found in this account/region."),
                output.toString(StandardCharsets.UTF_8).lines().toList());
    }

    @Test
    void printsTheMoreStreamsNoticeAfterTheLastName() {
        clientFactory.when(FirehoseClient::create).thenReturn(firehoseClient);
        when(firehoseClient.listDeliveryStreams()).thenReturn(ListDeliveryStreamsResponse.builder()
                .deliveryStreamNames("stream-one").hasMoreDeliveryStreams(true).build());

        assertEquals(0, HelloFirehose.listDeliveryStreams());
        assertEquals(List.of("Hello, Amazon Data Firehose! Here are your delivery streams:", "  - stream-one",
                "Note: additional delivery streams exist beyond those listed above."),
                output.toString(StandardCharsets.UTF_8).lines().toList());
    }

    @Test
    void reportsTheMissingPermissionOnceAndClosesTheClient() {
        var denied = FirehoseException.builder()
                .awsErrorDetails(AwsErrorDetails.builder().errorCode("AccessDeniedException").build())
                .message("Access denied").statusCode(403).build();
        clientFactory.when(FirehoseClient::create).thenReturn(firehoseClient);
        when(firehoseClient.listDeliveryStreams()).thenThrow(denied);

        assertEquals(1, HelloFirehose.listDeliveryStreams());
        assertEquals(List.of("Access denied. Check that your IAM policy allows firehose:ListDeliveryStreams."),
                errors.toString(StandardCharsets.UTF_8).lines().toList());
        verify(firehoseClient).close();
    }

    @Test
    void preservesOtherServiceErrorsAndClosesTheClient() {
        var failure = FirehoseException.builder().message("Service unavailable").build();
        clientFactory.when(FirehoseClient::create).thenReturn(firehoseClient);
        when(firehoseClient.listDeliveryStreams()).thenThrow(failure);

        assertEquals(1, HelloFirehose.listDeliveryStreams());
        assertEquals(List.of("Firehose could not list delivery streams: " + failure.getMessage()),
                errors.toString(StandardCharsets.UTF_8).lines().toList());
        verify(firehoseClient).close();
    }

    @Test
    void explainsClientConfigurationFailuresWithTheSdkReason() {
        clientFactory.when(FirehoseClient::create).thenThrow(SdkClientException.create("Unable to load region"));

        assertEquals(1, HelloFirehose.listDeliveryStreams());
        assertEquals(List.of("Check your AWS Region, credentials, and network connection. "
                + "AWS SDK error: Unable to load region"), errors.toString(StandardCharsets.UTF_8).lines().toList());
    }

    @Test
    void reportsRequestTimeClientFailuresAndClosesTheClient() {
        clientFactory.when(FirehoseClient::create).thenReturn(firehoseClient);
        when(firehoseClient.listDeliveryStreams()).thenThrow(SdkClientException.create("Unable to load credentials"));

        assertEquals(1, HelloFirehose.listDeliveryStreams());
        assertEquals(List.of("Check your AWS Region, credentials, and network connection. "
                + "AWS SDK error: Unable to load credentials"), errors.toString(StandardCharsets.UTF_8).lines().toList());
        verify(firehoseClient).close();
    }
}
