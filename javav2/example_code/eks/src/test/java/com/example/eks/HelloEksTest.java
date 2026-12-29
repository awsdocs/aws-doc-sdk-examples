// Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
// SPDX-License-Identifier: Apache-2.0

package com.example.eks;

import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import software.amazon.awssdk.services.eks.EksClient;
import software.amazon.awssdk.services.eks.model.ListClustersRequest;
import software.amazon.awssdk.services.eks.model.ListClustersResponse;
import software.amazon.awssdk.services.eks.model.ServerException;

import java.util.List;

import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.when;

/**
 * Unit tests for HelloEks using Mockito.
 */
@ExtendWith(MockitoExtension.class)
class HelloEksTest {

    @Mock
    private EksClient eksClient;

    @Test
    void listAllClusters_success() {
        ListClustersResponse response = ListClustersResponse.builder()
            .clusters("cluster-1", "cluster-2")
            .nextToken(null)
            .build();

        when(eksClient.listClusters(any(ListClustersRequest.class)))
            .thenReturn(response);

        List<String> result = HelloEks.listAllClusters(eksClient);

        assertEquals(2, result.size());
        assertTrue(result.contains("cluster-1"));
        assertTrue(result.contains("cluster-2"));
    }

    @Test
    void listAllClusters_pagination() {
        ListClustersResponse page1 = ListClustersResponse.builder()
            .clusters("cluster-1")
            .nextToken("token-1")
            .build();

        ListClustersResponse page2 = ListClustersResponse.builder()
            .clusters("cluster-2")
            .nextToken(null)
            .build();

        when(eksClient.listClusters(any(ListClustersRequest.class)))
            .thenReturn(page1)
            .thenReturn(page2);

        List<String> result = HelloEks.listAllClusters(eksClient);

        assertEquals(2, result.size());
        assertTrue(result.contains("cluster-1"));
        assertTrue(result.contains("cluster-2"));
    }

    @Test
    void listAllClusters_empty() {
        ListClustersResponse response = ListClustersResponse.builder()
            .clusters()
            .nextToken(null)
            .build();

        when(eksClient.listClusters(any(ListClustersRequest.class)))
            .thenReturn(response);

        List<String> result = HelloEks.listAllClusters(eksClient);

        assertTrue(result.isEmpty());
    }

    @Test
    void listAllClusters_serverException() {
        when(eksClient.listClusters(any(ListClustersRequest.class)))
            .thenThrow(ServerException.builder().message("Server error").build());

        assertThrows(ServerException.class,
            () -> HelloEks.listAllClusters(eksClient));
    }
}
