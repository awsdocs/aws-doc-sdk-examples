// Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
// SPDX-License-Identifier: Apache-2.0

package com.example.eks;

import com.example.eks.scenario.EksActions;
import com.example.eks.scenario.EksScenario;
import org.junit.jupiter.api.AfterAll;
import org.junit.jupiter.api.Tag;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.TestInstance;
import software.amazon.awssdk.services.eks.EksAsyncClient;
import software.amazon.awssdk.services.cloudformation.CloudFormationAsyncClient;

import java.util.UUID;

/**
 * Integration test for the Amazon EKS Basics scenario.
 * <p>
 * This test runs the full scenario against real AWS services. It creates
 * resources named with a "wt-test-" prefix and a random UUID, and cleans
 * them up in an @AfterAll method even if the test fails.
 * <p>
 * WARNING: This test takes 30+ minutes to run and incurs AWS charges.
 */
@Tag("IntegrationTest")
@TestInstance(TestInstance.Lifecycle.PER_CLASS)
class EksIntegrationTest {

    private final String uniqueId = "wt-test-eks-" + UUID.randomUUID().toString().substring(0, 8);
    private final EksAsyncClient eksAsyncClient = EksAsyncClient.create();
    private final CloudFormationAsyncClient cfnAsyncClient = CloudFormationAsyncClient.create();
    private final EksActions eksActions = new EksActions(eksAsyncClient, cfnAsyncClient);

    private final String stackName = "wt-test-stack-" + uniqueId.substring(0, 8);
    private final String clusterName = "wt-test-clstr-" + uniqueId.substring(0, 8);
    private final String nodegroupName = "wt-test-ng-" + uniqueId.substring(0, 8);

    private volatile boolean stackCreated = false;
    private volatile boolean clusterCreated = false;
    private volatile boolean nodegroupCreated = false;

    @Test
    void testEksBasicsScenario() {
        // The scenario handles its own lifecycle. We use a simplified run here
        // that delegates to the scenario's runScenario method. The scenario
        // creates and cleans up resources internally.
        EksScenario scenario = new EksScenario(eksActions);
        scenario.runScenario(uniqueId);
    }

    @AfterAll
    void cleanupResources() {
        // The scenario's finally block handles cleanup. This is a safety net
        // in case the scenario did not complete cleanup.
        System.out.println("Integration test @AfterAll: Verifying cleanup...");

        try {
            eksActions.deleteNodegroup(clusterName, nodegroupName).join();
            eksActions.waitForNodegroupDeleted(clusterName, nodegroupName).join();
        } catch (Exception e) {
            System.out.println("Node group cleanup (may already be deleted): " + e.getMessage());
        }

        try {
            eksActions.deleteCluster(clusterName).join();
            eksActions.waitForClusterDeleted(clusterName).join();
        } catch (Exception e) {
            System.out.println("Cluster cleanup (may already be deleted): " + e.getMessage());
        }

        try {
            eksActions.deleteCloudFormationStack(stackName).join();
        } catch (Exception e) {
            System.out.println("Stack cleanup (may already be deleted): " + e.getMessage());
        }

        eksAsyncClient.close();
        cfnAsyncClient.close();
        System.out.println("Integration test cleanup complete.");
    }
}
