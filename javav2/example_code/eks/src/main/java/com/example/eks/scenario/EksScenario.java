// Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
// SPDX-License-Identifier: Apache-2.0

package com.example.eks.scenario;

// snippet-start:[eks.java2.scenario.main]
import software.amazon.awssdk.services.eks.EksAsyncClient;
import software.amazon.awssdk.services.eks.model.Addon;
import software.amazon.awssdk.services.eks.model.Cluster;
import software.amazon.awssdk.services.eks.model.Nodegroup;
import software.amazon.awssdk.services.cloudformation.CloudFormationAsyncClient;
import java.util.Arrays;
import java.util.List;
import java.util.Map;
import java.util.Scanner;

/**
 * Amazon EKS Basics Scenario - demonstrates the full lifecycle of an EKS cluster:
 * creating prerequisite infrastructure via CloudFormation, creating and configuring the
 * cluster, adding a managed node group, installing an add-on, inspecting resources,
 * and performing full cleanup.
 *
 * <p>This scenario involves long-running operations:
 * <ul>
 *   <li>EKS cluster creation: 10-15 minutes</li>
 *   <li>Node group creation: 3-5 minutes</li>
 *   <li>Cluster deletion: 5-10 minutes</li>
 * </ul>
 */
public class EksScenario {

    private static final String DASHES = new String(new char[80]).replace('\0', '-');

    private final EksActions eksActions;

    /**
     * Constructs the scenario with the given actions.
     *
     * @param eksActions the EKS actions wrapper
     */
    public EksScenario(EksActions eksActions) {
        this.eksActions = eksActions;
    }

    /**
     * Runs the full EKS basics scenario without user input (for integration testing).
     *
     * @param uniqueId a unique identifier for naming resources
     */
    public void runScenario(String uniqueId) {
        String stackName = "eks-basics-" + uniqueId;
        String clusterName = "eks-basics-cluster-" + uniqueId;
        String nodegroupName = "eks-basics-nodegroup-" + uniqueId;
        String addonName = "vpc-cni";

        String clusterRoleArn = null;
        String nodeRoleArn = null;
        List<String> subnetIds = null;
        boolean clusterCreated = false;
        boolean nodegroupCreated = false;
        boolean stackCreated = false;

        try {
            // Setup: Deploy CloudFormation Stack for Prerequisites.
            System.out.println(DASHES);
            System.out.println("Setup: Deploying CloudFormation stack for EKS prerequisites...");
            System.out.println("Stack creation in progress. This may take 2-3 minutes...");
            System.out.println(DASHES);

            String templateBody = getCloudFormationTemplate(uniqueId);
            Map<String, String> outputs = eksActions.deployCloudFormationStack(stackName, templateBody).join();
            stackCreated = true;

            String vpcId = outputs.get("VpcId");
            String subnetIdsStr = outputs.get("SubnetIds");
            clusterRoleArn = outputs.get("ClusterRoleArn");
            nodeRoleArn = outputs.get("NodeRoleArn");
            subnetIds = Arrays.asList(subnetIdsStr.split(","));

            System.out.println("Stack '" + stackName + "' created successfully.");
            System.out.println("  VPC ID: " + vpcId);
            System.out.println("  Subnet IDs: " + subnetIdsStr);
            System.out.println("  Cluster Role ARN: " + clusterRoleArn);
            System.out.println("  Node Role ARN: " + nodeRoleArn);

            // Step 1: Create an Amazon EKS Cluster.
            System.out.println(DASHES);
            System.out.println("Step 1: Creating EKS cluster '" + clusterName + "'...");
            System.out.println(DASHES);

            Cluster createdCluster = eksActions.createCluster(clusterName, clusterRoleArn, subnetIds).join();
            System.out.println("Cluster creation initiated. Status: " + createdCluster.statusAsString());
            System.out.println("Waiting for cluster to become active. This typically takes 10-15 minutes...");

            Cluster activeCluster = eksActions.waitForClusterActive(clusterName).join();
            clusterCreated = true;
            System.out.println("Cluster '" + clusterName + "' is now " + activeCluster.statusAsString() + ".");
            System.out.println("  ARN: " + activeCluster.arn());
            System.out.println("  Kubernetes Version: " + activeCluster.version());
            System.out.println("  Endpoint: " + activeCluster.endpoint());
            System.out.println("  Platform Version: " + activeCluster.platformVersion());

            // Step 2: Describe the EKS Cluster.
            System.out.println(DASHES);
            System.out.println("Step 2: Describing cluster details...");
            System.out.println(DASHES);

            Cluster describedCluster = eksActions.describeCluster(clusterName).join();
            System.out.println("Cluster details:");
            System.out.println("  Name: " + describedCluster.name());
            System.out.println("  Status: " + describedCluster.statusAsString());
            System.out.println("  Kubernetes Version: " + describedCluster.version());
            System.out.println("  Platform Version: " + describedCluster.platformVersion());
            System.out.println("  Endpoint: " + describedCluster.endpoint());
            if (describedCluster.resourcesVpcConfig() != null) {
                System.out.println("  VPC ID: " + describedCluster.resourcesVpcConfig().vpcId());
                System.out.println("  Cluster Security Group: " + describedCluster.resourcesVpcConfig().clusterSecurityGroupId());
            }
            if (describedCluster.identity() != null && describedCluster.identity().oidc() != null) {
                System.out.println("  OIDC Issuer: " + describedCluster.identity().oidc().issuer());
            }
            if (describedCluster.certificateAuthority() != null) {
                String certData = describedCluster.certificateAuthority().data();
                if (certData != null && certData.length() > 20) {
                    System.out.println("  Certificate Authority: (truncated) " + certData.substring(0, 20) + "...");
                }
            }

            // Step 3: List EKS Clusters.
            System.out.println(DASHES);
            System.out.println("Step 3: Listing EKS clusters in this region...");
            System.out.println(DASHES);

            List<String> clusters = eksActions.listClusters().join();
            for (String c : clusters) {
                System.out.println("  - " + c);
            }
            System.out.println("Found " + clusters.size() + " cluster(s).");

            // Step 4: Create a Managed Node Group.
            System.out.println(DASHES);
            System.out.println("Step 4: Creating managed node group '" + nodegroupName + "'...");
            System.out.println(DASHES);

            Nodegroup createdNodegroup = eksActions.createNodegroup(clusterName, nodegroupName, nodeRoleArn, subnetIds).join();
            System.out.println("Node group creation initiated. Status: " + createdNodegroup.statusAsString());
            System.out.println("Waiting for node group to become active. This typically takes 3-5 minutes...");

            Nodegroup activeNodegroup = eksActions.waitForNodegroupActive(clusterName, nodegroupName).join();
            nodegroupCreated = true;
            System.out.println("Node group '" + nodegroupName + "' is now " + activeNodegroup.statusAsString() + ".");
            System.out.println("  ARN: " + activeNodegroup.nodegroupArn());
            System.out.println("  Instance Types: " + activeNodegroup.instanceTypes());
            if (activeNodegroup.scalingConfig() != null) {
                System.out.println("  Scaling: min=" + activeNodegroup.scalingConfig().minSize()
                    + ", max=" + activeNodegroup.scalingConfig().maxSize()
                    + ", desired=" + activeNodegroup.scalingConfig().desiredSize());
            }
            System.out.println("  AMI Type: " + activeNodegroup.amiTypeAsString());

            // Step 5: Describe the Node Group.
            System.out.println(DASHES);
            System.out.println("Step 5: Describing node group details...");
            System.out.println(DASHES);

            Nodegroup describedNodegroup = eksActions.describeNodegroup(clusterName, nodegroupName).join();
            System.out.println("Node group details:");
            System.out.println("  Name: " + describedNodegroup.nodegroupName());
            System.out.println("  Status: " + describedNodegroup.statusAsString());
            System.out.println("  Instance Types: " + describedNodegroup.instanceTypes());
            System.out.println("  AMI Type: " + describedNodegroup.amiTypeAsString());
            System.out.println("  Capacity Type: " + describedNodegroup.capacityTypeAsString());
            if (describedNodegroup.scalingConfig() != null) {
                System.out.println("  Scaling Config: min=" + describedNodegroup.scalingConfig().minSize()
                    + ", max=" + describedNodegroup.scalingConfig().maxSize()
                    + ", desired=" + describedNodegroup.scalingConfig().desiredSize());
            }
            System.out.println("  Node Role: " + describedNodegroup.nodeRole());
            System.out.println("  Subnets: " + describedNodegroup.subnets());

            // Step 6: List Node Groups.
            System.out.println(DASHES);
            System.out.println("Step 6: Listing node groups for cluster '" + clusterName + "'...");
            System.out.println(DASHES);

            List<String> nodegroups = eksActions.listNodegroups(clusterName).join();
            for (String ng : nodegroups) {
                System.out.println("  - " + ng);
            }
            System.out.println("Found " + nodegroups.size() + " node group(s).");

            // Step 7: Create an Add-on.
            System.out.println(DASHES);
            System.out.println("Step 7: Installing add-on '" + addonName + "' on cluster '" + clusterName + "'...");
            System.out.println(DASHES);

            Addon createdAddon = eksActions.createAddon(clusterName, addonName).join();
            System.out.println("Add-on creation initiated. Status: " + createdAddon.statusAsString());
            System.out.println("Waiting for add-on to become active...");

            Addon activeAddon = eksActions.waitForAddonActive(clusterName, addonName).join();
            System.out.println("Add-on '" + addonName + "' is now " + activeAddon.statusAsString() + ".");
            System.out.println("  ARN: " + activeAddon.addonArn());
            System.out.println("  Version: " + activeAddon.addonVersion());

            // Step 8: Describe the Add-on.
            System.out.println(DASHES);
            System.out.println("Step 8: Describing add-on details...");
            System.out.println(DASHES);

            Addon describedAddon = eksActions.describeAddon(clusterName, addonName).join();
            System.out.println("Add-on details:");
            System.out.println("  Name: " + describedAddon.addonName());
            System.out.println("  Status: " + describedAddon.statusAsString());
            System.out.println("  Version: " + describedAddon.addonVersion());
            System.out.println("  Created: " + describedAddon.createdAt());
            System.out.println("  Modified: " + describedAddon.modifiedAt());

        } catch (Exception e) {
            System.err.println("Scenario encountered an error: " + e.getMessage());
            e.printStackTrace();
        } finally {
            // Cleanup: delete resources in reverse dependency order.
            System.out.println(DASHES);
            System.out.println("Cleanup: Deleting all resources...");
            System.out.println(DASHES);

            if (nodegroupCreated) {
                try {
                    System.out.println("Deleting node group '" + nodegroupName + "'...");
                    eksActions.deleteNodegroup(clusterName, nodegroupName).join();
                    System.out.println("Waiting for node group deletion. This typically takes 3-5 minutes...");
                    eksActions.waitForNodegroupDeleted(clusterName, nodegroupName).join();
                    System.out.println("Node group '" + nodegroupName + "' has been deleted.");
                } catch (Exception e) {
                    System.err.println("Warning: Failed to delete node group: " + e.getMessage());
                }
            }

            if (clusterCreated) {
                try {
                    System.out.println("Deleting EKS cluster '" + clusterName + "'...");
                    eksActions.deleteCluster(clusterName).join();
                    System.out.println("Waiting for cluster deletion. This typically takes 5-10 minutes...");
                    eksActions.waitForClusterDeleted(clusterName).join();
                    System.out.println("Cluster '" + clusterName + "' has been deleted.");
                } catch (Exception e) {
                    System.err.println("Warning: Failed to delete cluster: " + e.getMessage());
                }
            }

            if (stackCreated) {
                try {
                    System.out.println("Deleting CloudFormation stack '" + stackName + "'...");
                    eksActions.deleteCloudFormationStack(stackName).join();
                    System.out.println("CloudFormation stack deleted successfully.");
                } catch (Exception e) {
                    System.err.println("Warning: Failed to delete CloudFormation stack: " + e.getMessage());
                }
            }

            System.out.println(DASHES);
            System.out.println("All resources have been cleaned up.");
            System.out.println(DASHES);
        }
    }

    /**
     * Returns the CloudFormation template that creates the prerequisite VPC, subnets,
     * and IAM roles for an EKS cluster.
     */
    private String getCloudFormationTemplate(String uniqueId) {
        return """
            AWSTemplateFormatVersion: '2010-09-09'
            Description: EKS Basics prerequisites - VPC, subnets, and IAM roles
            Resources:
              Vpc:
                Type: AWS::EC2::VPC
                Properties:
                  CidrBlock: 10.0.0.0/16
                  EnableDnsSupport: true
                  EnableDnsHostnames: true
                  Tags:
                    - Key: Name
                      Value: !Sub 'eks-basics-vpc-""" + uniqueId + """
            '
              InternetGateway:
                Type: AWS::EC2::InternetGateway
              AttachGateway:
                Type: AWS::EC2::VPCGatewayAttachment
                Properties:
                  VpcId: !Ref Vpc
                  InternetGatewayId: !Ref InternetGateway
              RouteTable:
                Type: AWS::EC2::RouteTable
                Properties:
                  VpcId: !Ref Vpc
              PublicRoute:
                Type: AWS::EC2::Route
                DependsOn: AttachGateway
                Properties:
                  RouteTableId: !Ref RouteTable
                  DestinationCidrBlock: 0.0.0.0/0
                  GatewayId: !Ref InternetGateway
              SubnetA:
                Type: AWS::EC2::Subnet
                Properties:
                  VpcId: !Ref Vpc
                  CidrBlock: 10.0.1.0/24
                  AvailabilityZone: !Select [ 0, !GetAZs '' ]
                  MapPublicIpOnLaunch: true
                  Tags:
                    - Key: Name
                      Value: eks-basics-subnet-a
              SubnetB:
                Type: AWS::EC2::Subnet
                Properties:
                  VpcId: !Ref Vpc
                  CidrBlock: 10.0.2.0/24
                  AvailabilityZone: !Select [ 1, !GetAZs '' ]
                  MapPublicIpOnLaunch: true
                  Tags:
                    - Key: Name
                      Value: eks-basics-subnet-b
              SubnetARouteTableAssociation:
                Type: AWS::EC2::SubnetRouteTableAssociation
                Properties:
                  SubnetId: !Ref SubnetA
                  RouteTableId: !Ref RouteTable
              SubnetBRouteTableAssociation:
                Type: AWS::EC2::SubnetRouteTableAssociation
                Properties:
                  SubnetId: !Ref SubnetB
                  RouteTableId: !Ref RouteTable
              ClusterRole:
                Type: AWS::IAM::Role
                Properties:
                  RoleName: !Sub 'eks-basics-cluster-role-""" + uniqueId + """
            '
                  AssumeRolePolicyDocument:
                    Version: '2012-10-17'
                    Statement:
                      - Effect: Allow
                        Principal:
                          Service: eks.amazonaws.com
                        Action: sts:AssumeRole
                  ManagedPolicyArns:
                    - arn:aws:iam::aws:policy/AmazonEKSClusterPolicy
              NodeRole:
                Type: AWS::IAM::Role
                Properties:
                  RoleName: !Sub 'eks-basics-node-role-""" + uniqueId + """
            '
                  AssumeRolePolicyDocument:
                    Version: '2012-10-17'
                    Statement:
                      - Effect: Allow
                        Principal:
                          Service: ec2.amazonaws.com
                        Action: sts:AssumeRole
                  ManagedPolicyArns:
                    - arn:aws:iam::aws:policy/AmazonEKSWorkerNodePolicy
                    - arn:aws:iam::aws:policy/AmazonEKS_CNI_Policy
                    - arn:aws:iam::aws:policy/AmazonEC2ContainerRegistryReadOnly
            Outputs:
              VpcId:
                Value: !Ref Vpc
              SubnetIds:
                Value: !Join [ ',', [ !Ref SubnetA, !Ref SubnetB ] ]
              ClusterRoleArn:
                Value: !GetAtt ClusterRole.Arn
              NodeRoleArn:
                Value: !GetAtt NodeRole.Arn
            """;
    }

    public static void main(String[] args) {
        String uniqueId = java.util.UUID.randomUUID().toString().substring(0, 8);

        System.out.println(DASHES);
        System.out.println("Welcome to the Amazon EKS Basics Scenario!");
        System.out.println("This scenario demonstrates the full lifecycle of an EKS cluster.");
        System.out.println("Unique ID for this run: " + uniqueId);
        System.out.println(DASHES);

        try (EksAsyncClient eksAsyncClient = EksAsyncClient.create();
             CloudFormationAsyncClient cfnAsyncClient = CloudFormationAsyncClient.create()) {

            EksActions actions = new EksActions(eksAsyncClient, cfnAsyncClient);
            EksScenario scenario = new EksScenario(actions);

            Scanner scanner = new Scanner(System.in);
            System.out.println("Press Enter to begin the scenario (this will take 30+ minutes)...");
            scanner.nextLine();

            scenario.runScenario(uniqueId);
        }

        System.out.println(DASHES);
        System.out.println("Amazon EKS Basics Scenario is complete.");
        System.out.println(DASHES);
    }
}
// snippet-end:[eks.java2.scenario.main]
