// Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
// SPDX-License-Identifier: Apache-2.0

// snippet-start:[firehose.java2.hello.main]
package com.example.firehose;

import software.amazon.awssdk.core.exception.SdkClientException;
import software.amazon.awssdk.services.firehose.FirehoseClient;
import software.amazon.awssdk.services.firehose.model.FirehoseException;
import software.amazon.awssdk.services.firehose.model.ListDeliveryStreamsResponse;

import java.util.List;

/**
 * Hello Amazon Data Firehose - lists delivery streams in the caller's account.
 */
public class HelloFirehose {

    public static void main(String[] args) {
        int status = listDeliveryStreams();
        if (status != 0) {
            System.exit(status);
        }
    }

    static int listDeliveryStreams() {
        try (FirehoseClient firehoseClient = FirehoseClient.create()) {
            ListDeliveryStreamsResponse response = firehoseClient.listDeliveryStreams();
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
            return 0;
        } catch (FirehoseException e) {
            if (e.awsErrorDetails() != null && "AccessDeniedException".equals(e.awsErrorDetails().errorCode())) {
                System.err.println("Access denied. Check that your IAM policy allows firehose:ListDeliveryStreams.");
            } else {
                System.err.println("Firehose could not list delivery streams: " + e.getMessage());
            }
        } catch (SdkClientException e) {
            System.err.println("Check your AWS Region, credentials, and network connection. "
                    + "AWS SDK error: " + e.getMessage());
        }
        return 1;
    }
}
// snippet-end:[firehose.java2.hello.main]
