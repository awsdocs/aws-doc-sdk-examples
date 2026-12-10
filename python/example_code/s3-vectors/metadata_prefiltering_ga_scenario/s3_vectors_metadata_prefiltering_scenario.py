# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

"""
Amazon S3 Vectors — Metadata Prefiltering Basics Scenario

This scenario demonstrates a complete workflow for Amazon S3 Vectors with
emphasis on the metadata prefiltering capability (ENHANCED index mode):

1. Create a vector bucket.
2. Set the bucket default index mode to ENHANCED.
3. Create a vector index (inherits ENHANCED mode).
4. Verify the index configuration with GetIndex.
5. Add vectors with rich metadata (filterable and non-filterable keys).
6. Query vectors with a metadata filter using ENHANCED mode.
7. Upgrade an existing index to ENHANCED mode with UpdateIndexMode.
8. Clean up all resources.
"""

# snippet-start:[python.example_code.s3vectors.MetadataPrefilteringScenario]
import logging
import random

import boto3
from botocore.exceptions import ClientError

from s3_vectors_wrapper import S3VectorsWrapper

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
DIMENSION = 384
DISTANCE_METRIC = "cosine"
DATA_TYPE = "float32"
NON_FILTERABLE_KEYS = ["description"]


# Sample product vectors with metadata are built by build_sample_vectors().
def build_sample_vectors() -> list:
    """
    Builds sample product vectors with metadata. Each call generates new random
    vector data, so every run of the scenario uses different vectors.

    :return: A list of vector dicts with key, data, and metadata.
    """
    return [
        {
            "key": "product-001",
            "data": {"float32": [random.uniform(0.01, 1.0) for _ in range(DIMENSION)]},
            "metadata": {
                "category": "electronics",
                "price": 79.99,
                "inStock": True,
                "description": "Wireless Bluetooth earbuds with noise cancellation",
            },
        },
        {
            "key": "product-002",
            "data": {"float32": [random.uniform(0.01, 1.0) for _ in range(DIMENSION)]},
            "metadata": {
                "category": "electronics",
                "price": 149.99,
                "inStock": True,
                "description": "Smart fitness tracker with heart rate monitor",
            },
        },
        {
            "key": "product-003",
            "data": {"float32": [random.uniform(0.01, 1.0) for _ in range(DIMENSION)]},
            "metadata": {
                "category": "clothing",
                "price": 45.00,
                "inStock": False,
                "description": "Lightweight running jacket",
            },
        },
        {
            "key": "product-004",
            "data": {"float32": [random.uniform(0.01, 1.0) for _ in range(DIMENSION)]},
            "metadata": {
                "category": "books",
                "price": 24.99,
                "inStock": True,
                "description": "Introduction to machine learning textbook",
            },
        },
        {
            "key": "product-005",
            "data": {"float32": [random.uniform(0.01, 1.0) for _ in range(DIMENSION)]},
            "metadata": {
                "category": "electronics",
                "price": 299.99,
                "inStock": True,
                "description": "Portable wireless speaker with surround sound",
            },
        },
    ]


class MetadataPrefilteringScenario:
    """Runs the S3 Vectors Metadata Prefiltering basics scenario."""

    def __init__(self, wrapper: S3VectorsWrapper):
        """
        :param wrapper: An S3VectorsWrapper that wraps S3 Vectors operations.
        """
        self.wrapper = wrapper

    def run(self, vector_bucket_name: str, index_name: str) -> None:
        """
        Runs the full scenario.

        :param vector_bucket_name: Name for the demo vector bucket.
        :param index_name: Name for the demo vector index.
        """
        print("-" * 68)
        print(" Amazon S3 Vectors — Metadata Prefiltering Basics Scenario")
        print("-" * 68)

        try:
            # ------------------------------------------------------------------
            # Step 1: Create a vector bucket
            # ------------------------------------------------------------------
            print("\nStep 1: Creating vector bucket '%s'..." % vector_bucket_name)
            bucket_arn = self.wrapper.create_vector_bucket(vector_bucket_name)
            print("  Vector bucket created: %s" % bucket_arn)

            # ------------------------------------------------------------------
            # Step 2: Set the bucket default index mode to ENHANCED
            # ------------------------------------------------------------------
            print("\nStep 2: Setting bucket default index mode to ENHANCED...")
            self.wrapper.put_vector_bucket_default_index_mode(
                vector_bucket_name, "ENHANCED"
            )
            print("  Default index mode set to ENHANCED.")

            # ------------------------------------------------------------------
            # Step 3: Create a vector index
            # ------------------------------------------------------------------
            print(
                "\nStep 3: Creating vector index '%s' (dimension=%d, metric=%s)..."
                % (index_name, DIMENSION, DISTANCE_METRIC)
            )
            index_arn = self.wrapper.create_index(
                vector_bucket_name=vector_bucket_name,
                index_name=index_name,
                data_type=DATA_TYPE,
                dimension=DIMENSION,
                distance_metric=DISTANCE_METRIC,
                non_filterable_metadata_keys=NON_FILTERABLE_KEYS,
            )
            print("  Index created: %s" % index_arn)

            # ------------------------------------------------------------------
            # Step 4: Verify the index configuration
            # ------------------------------------------------------------------
            print("\nStep 4: Verifying index configuration...")
            index_info = self.wrapper.get_index(vector_bucket_name, index_name)
            print("  Dimension      : %s" % index_info.get("dimension"))
            print("  Distance metric: %s" % index_info.get("distanceMetric"))
            print("  Data type      : %s" % index_info.get("dataType"))
            print("  Index mode     : %s" % index_info.get("indexMode"))
            assert index_info.get("dimension") == DIMENSION, "Dimension mismatch!"
            assert (
                index_info.get("distanceMetric") == DISTANCE_METRIC
            ), "Metric mismatch!"
            print("  Configuration verified ✓")

            # ------------------------------------------------------------------
            # Step 5: Add vectors with metadata
            # ------------------------------------------------------------------
            sample_vectors = build_sample_vectors()
            print(
                "\nStep 5: Inserting %d sample vectors with metadata..."
                % len(sample_vectors)
            )
            self.wrapper.put_vectors(vector_bucket_name, index_name, sample_vectors)
            print("  Vectors inserted successfully.")

            # ------------------------------------------------------------------
            # Step 6: Query vectors with metadata filter (ENHANCED mode)
            # ------------------------------------------------------------------
            print(
                "\nStep 6: Querying vectors — category='electronics' AND price < 100..."
            )
            query_vector = {
                "float32": [random.uniform(0.01, 1.0) for _ in range(DIMENSION)]
            }
            filter_expr = {
                "$and": [
                    {"category": {"$eq": "electronics"}},
                    {"price": {"$lt": 100}},
                ]
            }
            results = self.wrapper.query_vectors(
                vector_bucket_name=vector_bucket_name,
                index_name=index_name,
                query_vector=query_vector,
                top_k=5,
                filter_expression=filter_expr,
                return_metadata=True,
                return_distance=True,
            )
            print("  Returned %d result(s):" % len(results))
            for r in results:
                print(
                    "    key=%s  distance=%.4f  metadata=%s"
                    % (r.get("key"), r.get("distance", 0), r.get("metadata"))
                )

            # ------------------------------------------------------------------
            # Step 7: Demonstrate UpdateIndexMode (upgrade to ENHANCED)
            # ------------------------------------------------------------------
            # The index already inherited ENHANCED from the bucket default, so this
            # call does not change its state. It demonstrates the API, which you
            # would use to upgrade an index created in CLASSIC mode.
            print(
                "\nStep 7: Demonstrating UpdateIndexMode — setting index to ENHANCED..."
                "\n  (The index is already ENHANCED, so this call demonstrates the API.)"
            )
            self.wrapper.update_index_mode(vector_bucket_name, index_name, "ENHANCED")
            print("  Index mode updated to ENHANCED.")

        finally:
            # ------------------------------------------------------------------
            # Cleanup
            # ------------------------------------------------------------------
            print("\nCleaning up resources...")
            try:
                self.wrapper.delete_index(vector_bucket_name, index_name)
                print("  Deleted index '%s'." % index_name)
            except ClientError as err:
                logger.info("Cleanup — delete index: %s", err)
            try:
                self.wrapper.delete_vector_bucket(vector_bucket_name)
                print("  Deleted vector bucket '%s'." % vector_bucket_name)
            except ClientError as err:
                logger.info("Cleanup — delete bucket: %s", err)

        print("\nScenario complete.")


def main():
    """Entry point for the scenario."""
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")

    suffix = random.randint(1000, 9999)
    bucket_name = "vectors-prefilter-demo-%d" % suffix
    index_name = "product-index-%d" % suffix

    s3vectors_client = boto3.client("s3vectors")
    wrapper = S3VectorsWrapper(s3vectors_client)
    scenario = MetadataPrefilteringScenario(wrapper)
    scenario.run(bucket_name, index_name)


if __name__ == "__main__":
    main()
# snippet-end:[python.example_code.s3vectors.MetadataPrefilteringScenario]
