// Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
// SPDX-License-Identifier: Apache-2.0

// snippet-start:[firehose.java2.hello.main]
package com.example.firehose;

import software.amazon.awssdk.services.firehose.FirehoseClient;
import software.amazon.awssdk.services.firehose.model.FirehoseException;
import software.amazon.awssdk.services.firehose.model.ListDeliveryStreamsRequest;
import software.amazon.awssdk.services.firehose.model.ListDeliveryStreamsResponse;

import java.util.List;

/**
 * Hello Amazon Data Firehose - lists delivery streams in the caller's account.
 */
public class HelloFirehose {

    /**
     * Lists Firehose delivery streams using the provided client.
     *
     * @param firehoseClient the Firehose service client
     * @return the list of delivery stream names
     */
    public static List<String> listDeliveryStreams(FirehoseClient firehoseClient) {
        ListDeliveryStreamsResponse response = firehoseClient.listDeliveryStreams(
                ListDeliveryStreamsRequest.builder().build()
        );
        List<String> streamNames = response.deliveryStreamNames();

        if (streamNames.isEmpty()) {
            System.out.println("No Firehose delivery streams found in this account/region.");
        } else {
            System.out.println("Hello, Amazon Data Firehose! Here are your delivery streams:");
            for (String name : streamNames) {
                System.out.println("  - " + name);
            }
        }
        if (response.hasMoreDeliveryStreams()) {
            System.out.println("Note: additional delivery streams exist beyond those listed above.");
        }
        return streamNames;
    }

    public static void main(String[] args) {
        try (FirehoseClient firehoseClient = FirehoseClient.create()) {
            listDeliveryStreams(firehoseClient);
        } catch (FirehoseException e) {
            System.err.println("Firehose error: " + e.getMessage());
            throw e;
        }
    }
}
// snippet-end:[firehose.java2.hello.main]
