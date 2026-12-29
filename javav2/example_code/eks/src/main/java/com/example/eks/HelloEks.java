// Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
// SPDX-License-Identifier: Apache-2.0

package com.example.eks;

// snippet-start:[eks.java2.hello.main]
import software.amazon.awssdk.services.eks.EksClient;
import software.amazon.awssdk.services.eks.model.ListClustersRequest;
import software.amazon.awssdk.services.eks.model.ListClustersResponse;
import software.amazon.awssdk.services.eks.model.ServerException;
import software.amazon.awssdk.services.eks.model.ServiceUnavailableException;
import java.util.ArrayList;
import java.util.List;

/**
 * Hello Amazon EKS - Lists all EKS clusters in the caller's account and Region.
 */
public class HelloEks {

    /**
     * Lists all EKS clusters using the provided client.
     *
     * @param eksClient the synchronous EKS client
     * @return a list of cluster names
     */
    public static List<String> listAllClusters(EksClient eksClient) {
        List<String> allClusters = new ArrayList<>();
        String nextToken = null;

        do {
            ListClustersRequest request = ListClustersRequest.builder()
                .maxResults(100)
                .nextToken(nextToken)
                .build();

            ListClustersResponse response = eksClient.listClusters(request);
            if (response.clusters() != null) {
                allClusters.addAll(response.clusters());
            }
            nextToken = response.nextToken();
        } while (nextToken != null);

        return allClusters;
    }

    public static void main(String[] args) {
        try (EksClient eksClient = EksClient.create()) {
            System.out.println("Hello, Amazon EKS! Let's list your clusters:\n");

            List<String> clusters = listAllClusters(eksClient);
            if (clusters.isEmpty()) {
                System.out.println("No EKS clusters found in this account/region.");
            } else {
                System.out.println("Found " + clusters.size() + " cluster(s):");
                for (String cluster : clusters) {
                    System.out.println("  - " + cluster);
                }
            }
        } catch (ServerException e) {
            System.err.println("Server error: " + e.getMessage());
        } catch (ServiceUnavailableException e) {
            System.err.println("Service unavailable: " + e.getMessage());
        }
    }
}
// snippet-end:[eks.java2.hello.main]
