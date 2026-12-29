// Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
// SPDX-License-Identifier: Apache-2.0

package com.example.eks;

import com.example.eks.scenario.EksActions;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import software.amazon.awssdk.services.eks.EksAsyncClient;
import software.amazon.awssdk.services.eks.model.Addon;
import software.amazon.awssdk.services.eks.model.ClientException;
import software.amazon.awssdk.services.eks.model.Cluster;
import software.amazon.awssdk.services.eks.model.CreateAddonRequest;
import software.amazon.awssdk.services.eks.model.CreateAddonResponse;
import software.amazon.awssdk.services.eks.model.CreateClusterRequest;
import software.amazon.awssdk.services.eks.model.CreateClusterResponse;
import software.amazon.awssdk.services.eks.model.CreateNodegroupRequest;
import software.amazon.awssdk.services.eks.model.CreateNodegroupResponse;
import software.amazon.awssdk.services.eks.model.DeleteClusterRequest;
import software.amazon.awssdk.services.eks.model.DeleteClusterResponse;
import software.amazon.awssdk.services.eks.model.DeleteNodegroupRequest;
import software.amazon.awssdk.services.eks.model.DeleteNodegroupResponse;
import software.amazon.awssdk.services.eks.model.DescribeAddonRequest;
import software.amazon.awssdk.services.eks.model.DescribeAddonResponse;
import software.amazon.awssdk.services.eks.model.DescribeClusterRequest;
import software.amazon.awssdk.services.eks.model.DescribeClusterResponse;
import software.amazon.awssdk.services.eks.model.DescribeNodegroupRequest;
import software.amazon.awssdk.services.eks.model.DescribeNodegroupResponse;
import software.amazon.awssdk.services.eks.model.InvalidParameterException;
import software.amazon.awssdk.services.eks.model.ListClustersRequest;
import software.amazon.awssdk.services.eks.model.ListClustersResponse;
import software.amazon.awssdk.services.eks.model.ListNodegroupsRequest;
import software.amazon.awssdk.services.eks.model.ListNodegroupsResponse;
import software.amazon.awssdk.services.eks.model.Nodegroup;
import software.amazon.awssdk.services.eks.model.ResourceInUseException;
import software.amazon.awssdk.services.eks.model.ResourceNotFoundException;
import software.amazon.awssdk.services.eks.model.ServerException;
import software.amazon.awssdk.services.cloudformation.CloudFormationAsyncClient;
import java.util.List;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.CompletionException;

import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.when;

/**
 * Unit tests for EksActions using Mockito.
 */
@ExtendWith(MockitoExtension.class)
class EksActionsTest {

    @Mock
    private EksAsyncClient eksAsyncClient;

    @Mock
    private CloudFormationAsyncClient cfnAsyncClient;

    private EksActions eksActions;

    @BeforeEach
    void setUp() {
        eksActions = new EksActions(eksAsyncClient, cfnAsyncClient);
    }

    // ---- CreateCluster tests ----

    @Test
    void createCluster_success() {
        Cluster cluster = Cluster.builder()
            .name("test-cluster")
            .arn("arn:aws:eks:us-east-1:123456789012:cluster/test-cluster")
            .status("CREATING")
            .build();

        CreateClusterResponse response = CreateClusterResponse.builder()
            .cluster(cluster)
            .build();

        when(eksAsyncClient.createCluster(any(CreateClusterRequest.class)))
            .thenReturn(CompletableFuture.completedFuture(response));

        Cluster result = eksActions.createCluster("test-cluster", "arn:role", List.of("subnet-1", "subnet-2")).join();

        assertNotNull(result);
        assertEquals("test-cluster", result.name());
    }

    @Test
    void createCluster_resourceInUseException() {
        ResourceInUseException exception = ResourceInUseException.builder()
            .message("Cluster already exists")
            .build();

        when(eksAsyncClient.createCluster(any(CreateClusterRequest.class)))
            .thenReturn(CompletableFuture.failedFuture(exception));

        CompletionException thrown = assertThrows(CompletionException.class,
            () -> eksActions.createCluster("test-cluster", "arn:role", List.of("subnet-1")).join());
        assertTrue(thrown.getCause() instanceof ResourceInUseException
            || thrown.getCause().getCause() instanceof ResourceInUseException);
    }

    // ---- DescribeCluster tests ----

    @Test
    void describeCluster_success() {
        Cluster cluster = Cluster.builder()
            .name("test-cluster")
            .status("ACTIVE")
            .version("1.31")
            .build();

        DescribeClusterResponse response = DescribeClusterResponse.builder()
            .cluster(cluster)
            .build();

        when(eksAsyncClient.describeCluster(any(DescribeClusterRequest.class)))
            .thenReturn(CompletableFuture.completedFuture(response));

        Cluster result = eksActions.describeCluster("test-cluster").join();

        assertNotNull(result);
        assertEquals("ACTIVE", result.statusAsString());
    }

    @Test
    void describeCluster_resourceNotFoundException() {
        ResourceNotFoundException exception = ResourceNotFoundException.builder()
            .message("Cluster not found")
            .build();

        when(eksAsyncClient.describeCluster(any(DescribeClusterRequest.class)))
            .thenReturn(CompletableFuture.failedFuture(exception));

        CompletionException thrown = assertThrows(CompletionException.class,
            () -> eksActions.describeCluster("nonexistent").join());
        assertTrue(thrown.getCause() instanceof ResourceNotFoundException
            || thrown.getCause().getCause() instanceof ResourceNotFoundException);
    }

    // ---- ListClusters tests ----

    @Test
    void listClusters_success() {
        ListClustersResponse response = ListClustersResponse.builder()
            .clusters("cluster-1", "cluster-2")
            .nextToken(null)
            .build();

        when(eksAsyncClient.listClusters(any(ListClustersRequest.class)))
            .thenReturn(CompletableFuture.completedFuture(response));

        List<String> result = eksActions.listClusters().join();

        assertEquals(2, result.size());
        assertTrue(result.contains("cluster-1"));
        assertTrue(result.contains("cluster-2"));
    }

    @Test
    void listClusters_serverException() {
        ServerException exception = ServerException.builder()
            .message("Internal server error")
            .build();

        when(eksAsyncClient.listClusters(any(ListClustersRequest.class)))
            .thenReturn(CompletableFuture.failedFuture(exception));

        CompletionException thrown = assertThrows(CompletionException.class,
            () -> eksActions.listClusters().join());
        assertTrue(thrown.getCause() instanceof ServerException
            || thrown.getCause().getCause() instanceof ServerException);
    }

    // ---- CreateNodegroup tests ----

    @Test
    void createNodegroup_success() {
        Nodegroup nodegroup = Nodegroup.builder()
            .nodegroupName("test-nodegroup")
            .status("CREATING")
            .build();

        CreateNodegroupResponse response = CreateNodegroupResponse.builder()
            .nodegroup(nodegroup)
            .build();

        when(eksAsyncClient.createNodegroup(any(CreateNodegroupRequest.class)))
            .thenReturn(CompletableFuture.completedFuture(response));

        Nodegroup result = eksActions.createNodegroup("test-cluster", "test-nodegroup", "arn:role", List.of("subnet-1")).join();

        assertNotNull(result);
        assertEquals("test-nodegroup", result.nodegroupName());
    }

    @Test
    void createNodegroup_invalidParameterException() {
        InvalidParameterException exception = InvalidParameterException.builder()
            .message("Invalid subnet ID")
            .build();

        when(eksAsyncClient.createNodegroup(any(CreateNodegroupRequest.class)))
            .thenReturn(CompletableFuture.failedFuture(exception));

        CompletionException thrown = assertThrows(CompletionException.class,
            () -> eksActions.createNodegroup("test-cluster", "test-ng", "arn:role", List.of("bad-subnet")).join());
        assertTrue(thrown.getCause() instanceof InvalidParameterException
            || thrown.getCause().getCause() instanceof InvalidParameterException);
    }

    // ---- DescribeNodegroup tests ----

    @Test
    void describeNodegroup_success() {
        Nodegroup nodegroup = Nodegroup.builder()
            .nodegroupName("test-nodegroup")
            .status("ACTIVE")
            .build();

        DescribeNodegroupResponse response = DescribeNodegroupResponse.builder()
            .nodegroup(nodegroup)
            .build();

        when(eksAsyncClient.describeNodegroup(any(DescribeNodegroupRequest.class)))
            .thenReturn(CompletableFuture.completedFuture(response));

        Nodegroup result = eksActions.describeNodegroup("test-cluster", "test-nodegroup").join();

        assertNotNull(result);
        assertEquals("ACTIVE", result.statusAsString());
    }

    @Test
    void describeNodegroup_resourceNotFoundException() {
        ResourceNotFoundException exception = ResourceNotFoundException.builder()
            .message("Node group not found")
            .build();

        when(eksAsyncClient.describeNodegroup(any(DescribeNodegroupRequest.class)))
            .thenReturn(CompletableFuture.failedFuture(exception));

        CompletionException thrown = assertThrows(CompletionException.class,
            () -> eksActions.describeNodegroup("test-cluster", "nonexistent").join());
        assertTrue(thrown.getCause() instanceof ResourceNotFoundException
            || thrown.getCause().getCause() instanceof ResourceNotFoundException);
    }

    // ---- ListNodegroups tests ----

    @Test
    void listNodegroups_success() {
        ListNodegroupsResponse response = ListNodegroupsResponse.builder()
            .nodegroups("ng-1", "ng-2")
            .nextToken(null)
            .build();

        when(eksAsyncClient.listNodegroups(any(ListNodegroupsRequest.class)))
            .thenReturn(CompletableFuture.completedFuture(response));

        List<String> result = eksActions.listNodegroups("test-cluster").join();

        assertEquals(2, result.size());
        assertTrue(result.contains("ng-1"));
    }

    @Test
    void listNodegroups_clientException() {
        ClientException exception = ClientException.builder()
            .message("Invalid cluster name")
            .build();

        when(eksAsyncClient.listNodegroups(any(ListNodegroupsRequest.class)))
            .thenReturn(CompletableFuture.failedFuture(exception));

        CompletionException thrown = assertThrows(CompletionException.class,
            () -> eksActions.listNodegroups("bad-cluster").join());
        assertTrue(thrown.getCause() instanceof ClientException
            || thrown.getCause().getCause() instanceof ClientException);
    }

    // ---- CreateAddon tests ----

    @Test
    void createAddon_success() {
        Addon addon = Addon.builder()
            .addonName("vpc-cni")
            .status("CREATING")
            .build();

        CreateAddonResponse response = CreateAddonResponse.builder()
            .addon(addon)
            .build();

        when(eksAsyncClient.createAddon(any(CreateAddonRequest.class)))
            .thenReturn(CompletableFuture.completedFuture(response));

        Addon result = eksActions.createAddon("test-cluster", "vpc-cni").join();

        assertNotNull(result);
        assertEquals("vpc-cni", result.addonName());
    }

    @Test
    void createAddon_invalidParameterException() {
        InvalidParameterException exception = InvalidParameterException.builder()
            .message("Invalid add-on name")
            .build();

        when(eksAsyncClient.createAddon(any(CreateAddonRequest.class)))
            .thenReturn(CompletableFuture.failedFuture(exception));

        CompletionException thrown = assertThrows(CompletionException.class,
            () -> eksActions.createAddon("test-cluster", "bad-addon").join());
        assertTrue(thrown.getCause() instanceof InvalidParameterException
            || thrown.getCause().getCause() instanceof InvalidParameterException);
    }

    // ---- DescribeAddon tests ----

    @Test
    void describeAddon_success() {
        Addon addon = Addon.builder()
            .addonName("vpc-cni")
            .status("ACTIVE")
            .addonVersion("v1.18.5-eksbuild.1")
            .build();

        DescribeAddonResponse response = DescribeAddonResponse.builder()
            .addon(addon)
            .build();

        when(eksAsyncClient.describeAddon(any(DescribeAddonRequest.class)))
            .thenReturn(CompletableFuture.completedFuture(response));

        Addon result = eksActions.describeAddon("test-cluster", "vpc-cni").join();

        assertNotNull(result);
        assertEquals("ACTIVE", result.statusAsString());
    }

    @Test
    void describeAddon_resourceNotFoundException() {
        ResourceNotFoundException exception = ResourceNotFoundException.builder()
            .message("Add-on not found")
            .build();

        when(eksAsyncClient.describeAddon(any(DescribeAddonRequest.class)))
            .thenReturn(CompletableFuture.failedFuture(exception));

        CompletionException thrown = assertThrows(CompletionException.class,
            () -> eksActions.describeAddon("test-cluster", "nonexistent").join());
        assertTrue(thrown.getCause() instanceof ResourceNotFoundException
            || thrown.getCause().getCause() instanceof ResourceNotFoundException);
    }

    // ---- DeleteNodegroup tests ----

    @Test
    void deleteNodegroup_success() {
        Nodegroup nodegroup = Nodegroup.builder()
            .nodegroupName("test-nodegroup")
            .status("DELETING")
            .build();

        DeleteNodegroupResponse response = DeleteNodegroupResponse.builder()
            .nodegroup(nodegroup)
            .build();

        when(eksAsyncClient.deleteNodegroup(any(DeleteNodegroupRequest.class)))
            .thenReturn(CompletableFuture.completedFuture(response));

        Nodegroup result = eksActions.deleteNodegroup("test-cluster", "test-nodegroup").join();

        assertNotNull(result);
        assertEquals("DELETING", result.statusAsString());
    }

    @Test
    void deleteNodegroup_resourceNotFoundException() {
        ResourceNotFoundException exception = ResourceNotFoundException.builder()
            .message("Node group not found")
            .build();

        when(eksAsyncClient.deleteNodegroup(any(DeleteNodegroupRequest.class)))
            .thenReturn(CompletableFuture.failedFuture(exception));

        // For deleteNodegroup, ResourceNotFoundException is handled by printing a warning.
        // The whenComplete handler returns without rethrowing for this exception.
        // However, the CompletableFuture still completes exceptionally from the initial failure.
        CompletionException thrown = assertThrows(CompletionException.class,
            () -> eksActions.deleteNodegroup("test-cluster", "nonexistent").join());
        assertTrue(thrown.getCause() instanceof ResourceNotFoundException);
    }

    // ---- DeleteCluster tests ----

    @Test
    void deleteCluster_success() {
        Cluster cluster = Cluster.builder()
            .name("test-cluster")
            .status("DELETING")
            .build();

        DeleteClusterResponse response = DeleteClusterResponse.builder()
            .cluster(cluster)
            .build();

        when(eksAsyncClient.deleteCluster(any(DeleteClusterRequest.class)))
            .thenReturn(CompletableFuture.completedFuture(response));

        Cluster result = eksActions.deleteCluster("test-cluster").join();

        assertNotNull(result);
        assertEquals("DELETING", result.statusAsString());
    }

    @Test
    void deleteCluster_resourceInUseException() {
        ResourceInUseException exception = ResourceInUseException.builder()
            .message("Cluster has active node groups")
            .build();

        when(eksAsyncClient.deleteCluster(any(DeleteClusterRequest.class)))
            .thenReturn(CompletableFuture.failedFuture(exception));

        CompletionException thrown = assertThrows(CompletionException.class,
            () -> eksActions.deleteCluster("test-cluster").join());
        assertTrue(thrown.getCause() instanceof ResourceInUseException
            || thrown.getCause().getCause() instanceof ResourceInUseException);
    }
}
