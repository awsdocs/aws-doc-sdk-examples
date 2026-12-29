// Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
// SPDX-License-Identifier: Apache-2.0

package com.example.eks.scenario;

// snippet-start:[eks.java2.actions.main]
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
import software.amazon.awssdk.services.eks.model.NodegroupScalingConfig;
import software.amazon.awssdk.services.eks.model.ResolveConflicts;
import software.amazon.awssdk.services.eks.model.ResourceInUseException;
import software.amazon.awssdk.services.eks.model.ResourceNotFoundException;
import software.amazon.awssdk.services.eks.model.ServerException;
import software.amazon.awssdk.services.eks.model.VpcConfigRequest;
import software.amazon.awssdk.services.eks.waiters.EksAsyncWaiter;
import software.amazon.awssdk.services.cloudformation.CloudFormationAsyncClient;
import software.amazon.awssdk.services.cloudformation.model.Capability;
import software.amazon.awssdk.services.cloudformation.model.CreateStackRequest;
import software.amazon.awssdk.services.cloudformation.model.CreateStackResponse;
import software.amazon.awssdk.services.cloudformation.model.DeleteStackRequest;
import software.amazon.awssdk.services.cloudformation.model.DescribeStacksRequest;
import software.amazon.awssdk.services.cloudformation.model.DescribeStacksResponse;
import software.amazon.awssdk.services.cloudformation.model.Output;
import software.amazon.awssdk.services.cloudformation.model.Stack;
import software.amazon.awssdk.services.cloudformation.waiters.CloudFormationAsyncWaiter;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.CompletionException;

/**
 * Actions class for Amazon EKS operations using the asynchronous client.
 */
public class EksActions {

    private final EksAsyncClient eksAsyncClient;
    private final CloudFormationAsyncClient cfnAsyncClient;

    /**
     * Constructs EksActions with the specified async clients.
     *
     * @param eksAsyncClient          the asynchronous EKS client
     * @param cfnAsyncClient          the asynchronous CloudFormation client
     */
    public EksActions(EksAsyncClient eksAsyncClient, CloudFormationAsyncClient cfnAsyncClient) {
        this.eksAsyncClient = eksAsyncClient;
        this.cfnAsyncClient = cfnAsyncClient;
    }

    /**
     * Deploys a CloudFormation stack that creates the prerequisite VPC, subnets,
     * and IAM roles for an EKS cluster.
     *
     * @param stackName    the name of the stack to create
     * @param templateBody the CloudFormation template body (YAML or JSON)
     * @return a CompletableFuture containing a map of stack output keys to values
     */
    public CompletableFuture<Map<String, String>> deployCloudFormationStack(String stackName, String templateBody) {
        CreateStackRequest createStackRequest = CreateStackRequest.builder()
            .stackName(stackName)
            .templateBody(templateBody)
            .capabilities(Capability.CAPABILITY_NAMED_IAM)
            .build();

        return cfnAsyncClient.createStack(createStackRequest)
            .thenCompose(response -> {
                System.out.println("Stack creation initiated. Stack ID: " + response.stackId());
                System.out.println("Waiting for stack to reach CREATE_COMPLETE. This may take 2-3 minutes...");

                DescribeStacksRequest describeRequest = DescribeStacksRequest.builder()
                    .stackName(stackName)
                    .build();

                try (CloudFormationAsyncWaiter waiter = cfnAsyncClient.waiter()) {
                    return waiter.waitUntilStackCreateComplete(describeRequest)
                        .thenCompose(waiterResponse -> cfnAsyncClient.describeStacks(describeRequest));
                }
            })
            .thenApply(describeResponse -> {
                Stack stack = describeResponse.stacks().get(0);
                Map<String, String> outputs = new java.util.HashMap<>();
                for (Output output : stack.outputs()) {
                    outputs.put(output.outputKey(), output.outputValue());
                }
                return outputs;
            });
    }

    /**
     * Deletes a CloudFormation stack and waits for deletion to complete.
     *
     * @param stackName the name of the stack to delete
     * @return a CompletableFuture that completes when the stack is deleted
     */
    public CompletableFuture<Void> deleteCloudFormationStack(String stackName) {
        DeleteStackRequest deleteRequest = DeleteStackRequest.builder()
            .stackName(stackName)
            .build();

        return cfnAsyncClient.deleteStack(deleteRequest)
            .thenCompose(response -> {
                System.out.println("Stack deletion initiated. Waiting for stack deletion...");
                DescribeStacksRequest describeRequest = DescribeStacksRequest.builder()
                    .stackName(stackName)
                    .build();

                try (CloudFormationAsyncWaiter waiter = cfnAsyncClient.waiter()) {
                    return waiter.waitUntilStackDeleteComplete(describeRequest)
                        .thenApply(waiterResponse -> null);
                }
            });
    }

    // snippet-start:[eks.java2.create_cluster.main]
    /**
     * Creates an Amazon EKS cluster.
     *
     * @param clusterName the name of the cluster to create
     * @param roleArn     the ARN of the IAM role for the cluster
     * @param subnetIds   the subnet IDs for the cluster VPC configuration
     * @return a CompletableFuture containing the created Cluster
     */
    public CompletableFuture<Cluster> createCluster(String clusterName, String roleArn, List<String> subnetIds) {
        VpcConfigRequest vpcConfig = VpcConfigRequest.builder()
            .subnetIds(subnetIds)
            .endpointPublicAccess(true)
            .endpointPrivateAccess(false)
            .build();

        CreateClusterRequest request = CreateClusterRequest.builder()
            .name(clusterName)
            .roleArn(roleArn)
            .resourcesVpcConfig(vpcConfig)
            .build();

        return eksAsyncClient.createCluster(request)
            .thenApply(CreateClusterResponse::cluster)
            .whenComplete((cluster, exception) -> {
                if (exception != null) {
                    Throwable cause = exception instanceof CompletionException ? exception.getCause() : exception;
                    if (cause instanceof ResourceInUseException) {
                        throw new CompletionException("A cluster with the name '" + clusterName + "' already exists.", cause);
                    }
                    throw new CompletionException("Failed to create cluster: " + cause.getMessage(), cause);
                }
            });
    }
    // snippet-end:[eks.java2.create_cluster.main]

    /**
     * Waits for an EKS cluster to become ACTIVE.
     *
     * @param clusterName the name of the cluster
     * @return a CompletableFuture that completes when the cluster is active
     */
    public CompletableFuture<Cluster> waitForClusterActive(String clusterName) {
        DescribeClusterRequest request = DescribeClusterRequest.builder()
            .name(clusterName)
            .build();

        try (EksAsyncWaiter waiter = eksAsyncClient.waiter()) {
            return waiter.waitUntilClusterActive(request)
                .thenCompose(waiterResponse -> eksAsyncClient.describeCluster(request))
                .thenApply(DescribeClusterResponse::cluster);
        }
    }

    /**
     * Waits for an EKS cluster to be deleted.
     *
     * @param clusterName the name of the cluster
     * @return a CompletableFuture that completes when the cluster is deleted
     */
    public CompletableFuture<Void> waitForClusterDeleted(String clusterName) {
        DescribeClusterRequest request = DescribeClusterRequest.builder()
            .name(clusterName)
            .build();

        try (EksAsyncWaiter waiter = eksAsyncClient.waiter()) {
            return waiter.waitUntilClusterDeleted(request)
                .thenApply(waiterResponse -> null);
        }
    }

    // snippet-start:[eks.java2.describe_cluster.main]
    /**
     * Describes an Amazon EKS cluster.
     *
     * @param clusterName the name of the cluster to describe
     * @return a CompletableFuture containing the Cluster details
     */
    public CompletableFuture<Cluster> describeCluster(String clusterName) {
        DescribeClusterRequest request = DescribeClusterRequest.builder()
            .name(clusterName)
            .build();

        return eksAsyncClient.describeCluster(request)
            .thenApply(DescribeClusterResponse::cluster)
            .whenComplete((cluster, exception) -> {
                if (exception != null) {
                    Throwable cause = exception instanceof CompletionException ? exception.getCause() : exception;
                    if (cause instanceof ResourceNotFoundException) {
                        throw new CompletionException("Cluster '" + clusterName + "' does not exist.", cause);
                    }
                    throw new CompletionException("Failed to describe cluster: " + cause.getMessage(), cause);
                }
            });
    }
    // snippet-end:[eks.java2.describe_cluster.main]

    // snippet-start:[eks.java2.list_clusters.main]
    /**
     * Lists all Amazon EKS clusters in the account and Region, handling pagination.
     *
     * @return a CompletableFuture containing a list of cluster names
     */
    public CompletableFuture<List<String>> listClusters() {
        return listClustersPage(null, new ArrayList<>());
    }

    private CompletableFuture<List<String>> listClustersPage(String nextToken, List<String> accumulated) {
        ListClustersRequest request = ListClustersRequest.builder()
            .maxResults(100)
            .nextToken(nextToken)
            .build();

        return eksAsyncClient.listClusters(request)
            .thenCompose(response -> {
                if (response.clusters() != null) {
                    accumulated.addAll(response.clusters());
                }
                if (response.nextToken() != null) {
                    return listClustersPage(response.nextToken(), accumulated);
                }
                return CompletableFuture.completedFuture(accumulated);
            })
            .whenComplete((clusters, exception) -> {
                if (exception != null) {
                    Throwable cause = exception instanceof CompletionException ? exception.getCause() : exception;
                    if (cause instanceof ServerException) {
                        throw new CompletionException("Server error listing clusters. Retry with backoff.", cause);
                    }
                    throw new CompletionException("Failed to list clusters: " + cause.getMessage(), cause);
                }
            });
    }
    // snippet-end:[eks.java2.list_clusters.main]

    // snippet-start:[eks.java2.create_nodegroup.main]
    /**
     * Creates a managed node group for an EKS cluster.
     *
     * @param clusterName   the cluster name
     * @param nodegroupName the node group name
     * @param nodeRoleArn   the ARN of the node group IAM role
     * @param subnetIds     the subnet IDs
     * @return a CompletableFuture containing the created Nodegroup
     */
    public CompletableFuture<Nodegroup> createNodegroup(String clusterName, String nodegroupName,
                                                         String nodeRoleArn, List<String> subnetIds) {
        NodegroupScalingConfig scalingConfig = NodegroupScalingConfig.builder()
            .minSize(1)
            .maxSize(2)
            .desiredSize(1)
            .build();

        CreateNodegroupRequest request = CreateNodegroupRequest.builder()
            .clusterName(clusterName)
            .nodegroupName(nodegroupName)
            .nodeRole(nodeRoleArn)
            .subnets(subnetIds)
            .scalingConfig(scalingConfig)
            .instanceTypes("t3.medium")
            .amiType("AL2023_x86_64_STANDARD")
            .build();

        return eksAsyncClient.createNodegroup(request)
            .thenApply(CreateNodegroupResponse::nodegroup)
            .whenComplete((nodegroup, exception) -> {
                if (exception != null) {
                    Throwable cause = exception instanceof CompletionException ? exception.getCause() : exception;
                    if (cause instanceof InvalidParameterException) {
                        throw new CompletionException("Invalid parameter creating node group: " + cause.getMessage(), cause);
                    }
                    throw new CompletionException("Failed to create node group: " + cause.getMessage(), cause);
                }
            });
    }
    // snippet-end:[eks.java2.create_nodegroup.main]

    /**
     * Waits for a node group to become ACTIVE.
     *
     * @param clusterName   the cluster name
     * @param nodegroupName the node group name
     * @return a CompletableFuture that completes when the node group is active
     */
    public CompletableFuture<Nodegroup> waitForNodegroupActive(String clusterName, String nodegroupName) {
        DescribeNodegroupRequest request = DescribeNodegroupRequest.builder()
            .clusterName(clusterName)
            .nodegroupName(nodegroupName)
            .build();

        try (EksAsyncWaiter waiter = eksAsyncClient.waiter()) {
            return waiter.waitUntilNodegroupActive(request)
                .thenCompose(waiterResponse -> eksAsyncClient.describeNodegroup(request))
                .thenApply(DescribeNodegroupResponse::nodegroup);
        }
    }

    /**
     * Waits for a node group to be deleted.
     *
     * @param clusterName   the cluster name
     * @param nodegroupName the node group name
     * @return a CompletableFuture that completes when the node group is deleted
     */
    public CompletableFuture<Void> waitForNodegroupDeleted(String clusterName, String nodegroupName) {
        DescribeNodegroupRequest request = DescribeNodegroupRequest.builder()
            .clusterName(clusterName)
            .nodegroupName(nodegroupName)
            .build();

        try (EksAsyncWaiter waiter = eksAsyncClient.waiter()) {
            return waiter.waitUntilNodegroupDeleted(request)
                .thenApply(waiterResponse -> null);
        }
    }

    // snippet-start:[eks.java2.describe_nodegroup.main]
    /**
     * Describes a managed node group.
     *
     * @param clusterName   the cluster name
     * @param nodegroupName the node group name
     * @return a CompletableFuture containing the Nodegroup details
     */
    public CompletableFuture<Nodegroup> describeNodegroup(String clusterName, String nodegroupName) {
        DescribeNodegroupRequest request = DescribeNodegroupRequest.builder()
            .clusterName(clusterName)
            .nodegroupName(nodegroupName)
            .build();

        return eksAsyncClient.describeNodegroup(request)
            .thenApply(DescribeNodegroupResponse::nodegroup)
            .whenComplete((nodegroup, exception) -> {
                if (exception != null) {
                    Throwable cause = exception instanceof CompletionException ? exception.getCause() : exception;
                    if (cause instanceof ResourceNotFoundException) {
                        throw new CompletionException("Node group '" + nodegroupName + "' not found.", cause);
                    }
                    throw new CompletionException("Failed to describe node group: " + cause.getMessage(), cause);
                }
            });
    }
    // snippet-end:[eks.java2.describe_nodegroup.main]

    // snippet-start:[eks.java2.list_nodegroups.main]
    /**
     * Lists all managed node groups for a cluster, handling pagination.
     *
     * @param clusterName the cluster name
     * @return a CompletableFuture containing a list of node group names
     */
    public CompletableFuture<List<String>> listNodegroups(String clusterName) {
        return listNodegroupsPage(clusterName, null, new ArrayList<>());
    }

    private CompletableFuture<List<String>> listNodegroupsPage(String clusterName, String nextToken, List<String> accumulated) {
        ListNodegroupsRequest request = ListNodegroupsRequest.builder()
            .clusterName(clusterName)
            .maxResults(100)
            .nextToken(nextToken)
            .build();

        return eksAsyncClient.listNodegroups(request)
            .thenCompose(response -> {
                if (response.nodegroups() != null) {
                    accumulated.addAll(response.nodegroups());
                }
                if (response.nextToken() != null) {
                    return listNodegroupsPage(clusterName, response.nextToken(), accumulated);
                }
                return CompletableFuture.completedFuture(accumulated);
            })
            .whenComplete((nodegroups, exception) -> {
                if (exception != null) {
                    Throwable cause = exception instanceof CompletionException ? exception.getCause() : exception;
                    if (cause instanceof ClientException) {
                        throw new CompletionException("Client error listing node groups: " + cause.getMessage(), cause);
                    }
                    throw new CompletionException("Failed to list node groups: " + cause.getMessage(), cause);
                }
            });
    }
    // snippet-end:[eks.java2.list_nodegroups.main]

    // snippet-start:[eks.java2.create_addon.main]
    /**
     * Creates an Amazon EKS add-on on a cluster.
     *
     * @param clusterName the cluster name
     * @param addonName   the add-on name (e.g., "vpc-cni")
     * @return a CompletableFuture containing the created Addon
     */
    public CompletableFuture<Addon> createAddon(String clusterName, String addonName) {
        CreateAddonRequest request = CreateAddonRequest.builder()
            .clusterName(clusterName)
            .addonName(addonName)
            .resolveConflicts(ResolveConflicts.OVERWRITE)
            .build();

        return eksAsyncClient.createAddon(request)
            .thenApply(CreateAddonResponse::addon)
            .whenComplete((addon, exception) -> {
                if (exception != null) {
                    Throwable cause = exception instanceof CompletionException ? exception.getCause() : exception;
                    if (cause instanceof InvalidParameterException) {
                        throw new CompletionException("Invalid add-on name or version: " + cause.getMessage(), cause);
                    }
                    throw new CompletionException("Failed to create add-on: " + cause.getMessage(), cause);
                }
            });
    }
    // snippet-end:[eks.java2.create_addon.main]

    /**
     * Waits for an add-on to become ACTIVE.
     *
     * @param clusterName the cluster name
     * @param addonName   the add-on name
     * @return a CompletableFuture that completes when the add-on is active
     */
    public CompletableFuture<Addon> waitForAddonActive(String clusterName, String addonName) {
        DescribeAddonRequest request = DescribeAddonRequest.builder()
            .clusterName(clusterName)
            .addonName(addonName)
            .build();

        try (EksAsyncWaiter waiter = eksAsyncClient.waiter()) {
            return waiter.waitUntilAddonActive(request)
                .thenCompose(waiterResponse -> eksAsyncClient.describeAddon(request))
                .thenApply(DescribeAddonResponse::addon);
        }
    }

    // snippet-start:[eks.java2.describe_addon.main]
    /**
     * Describes an installed Amazon EKS add-on.
     *
     * @param clusterName the cluster name
     * @param addonName   the add-on name
     * @return a CompletableFuture containing the Addon details
     */
    public CompletableFuture<Addon> describeAddon(String clusterName, String addonName) {
        DescribeAddonRequest request = DescribeAddonRequest.builder()
            .clusterName(clusterName)
            .addonName(addonName)
            .build();

        return eksAsyncClient.describeAddon(request)
            .thenApply(DescribeAddonResponse::addon)
            .whenComplete((addon, exception) -> {
                if (exception != null) {
                    Throwable cause = exception instanceof CompletionException ? exception.getCause() : exception;
                    if (cause instanceof ResourceNotFoundException) {
                        throw new CompletionException("Add-on '" + addonName + "' not found on cluster.", cause);
                    }
                    throw new CompletionException("Failed to describe add-on: " + cause.getMessage(), cause);
                }
            });
    }
    // snippet-end:[eks.java2.describe_addon.main]

    // snippet-start:[eks.java2.delete_nodegroup.main]
    /**
     * Deletes a managed node group from a cluster.
     *
     * @param clusterName   the cluster name
     * @param nodegroupName the node group name
     * @return a CompletableFuture containing the deleted Nodegroup
     */
    public CompletableFuture<Nodegroup> deleteNodegroup(String clusterName, String nodegroupName) {
        DeleteNodegroupRequest request = DeleteNodegroupRequest.builder()
            .clusterName(clusterName)
            .nodegroupName(nodegroupName)
            .build();

        return eksAsyncClient.deleteNodegroup(request)
            .thenApply(DeleteNodegroupResponse::nodegroup)
            .whenComplete((nodegroup, exception) -> {
                if (exception != null) {
                    Throwable cause = exception instanceof CompletionException ? exception.getCause() : exception;
                    if (cause instanceof ResourceNotFoundException) {
                        System.out.println("Node group '" + nodegroupName + "' not found or already deleted.");
                        return;
                    }
                    throw new CompletionException("Failed to delete node group: " + cause.getMessage(), cause);
                }
            });
    }
    // snippet-end:[eks.java2.delete_nodegroup.main]

    // snippet-start:[eks.java2.delete_cluster.main]
    /**
     * Deletes an Amazon EKS cluster.
     *
     * @param clusterName the name of the cluster to delete
     * @return a CompletableFuture containing the deleted Cluster
     */
    public CompletableFuture<Cluster> deleteCluster(String clusterName) {
        DeleteClusterRequest request = DeleteClusterRequest.builder()
            .name(clusterName)
            .build();

        return eksAsyncClient.deleteCluster(request)
            .thenApply(DeleteClusterResponse::cluster)
            .whenComplete((cluster, exception) -> {
                if (exception != null) {
                    Throwable cause = exception instanceof CompletionException ? exception.getCause() : exception;
                    if (cause instanceof ResourceInUseException) {
                        throw new CompletionException(
                            "Cluster still has active resources. Delete all node groups first.", cause);
                    }
                    throw new CompletionException("Failed to delete cluster: " + cause.getMessage(), cause);
                }
            });
    }
    // snippet-end:[eks.java2.delete_cluster.main]
}
// snippet-end:[eks.java2.actions.main]
