// Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
// SPDX-License-Identifier: Apache-2.0

// snippet-start:[firehose.java2.hello.main]
package com.example.firehose;

import software.amazon.awssdk.core.exception.SdkClientException;
import software.amazon.awssdk.services.firehose.FirehoseClient;
import software.amazon.awssdk.services.firehose.model.FirehoseException;
import software.amazon.awssdk.services.firehose.model.ListDeliveryStreamsRequest;
import software.amazon.awssdk.services.firehose.model.ListDeliveryStreamsResponse;

import java.io.PrintStream;
import java.util.List;
import java.util.function.Supplier;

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
        int status = run(FirehoseClient::create, System.err);
        if (status != 0) {
            System.exit(status);
        }
    }

    static int run(Supplier<FirehoseClient> createClient, PrintStream err) {
        try (FirehoseClient firehoseClient = createClient.get()) {
            listDeliveryStreams(firehoseClient);
            return 0;
        } catch (FirehoseException e) {
            if (e.awsErrorDetails() != null && "AccessDeniedException".equals(e.awsErrorDetails().errorCode())) {
                err.println("Access denied. Check that your IAM policy allows firehose:ListDeliveryStreams.");
            } else {
                err.println("Firehose could not list delivery streams: " + e.getMessage());
            }
        } catch (SdkClientException e) {
            err.println("The AWS SDK could not complete the request. "
                    + "Check your AWS Region, credentials, and network connection.");
        }
        return 1;
    }
}
// snippet-end:[firehose.java2.hello.main]
