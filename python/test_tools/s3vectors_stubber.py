# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

"""
Stub functions that are used by the Amazon S3 Vectors unit tests.

When tests are run against an actual AWS account, the stubber class does not
set up stubs and passes all calls through to the Boto 3 client.
"""

from typing import Any, Optional

from test_tools.example_stubber import ExampleStubber


class S3VectorsStubber(ExampleStubber):
    """
    A class that implements stub functions used by Amazon S3 Vectors unit tests.

    The stubbed functions expect certain parameters to be passed to them as
    part of the tests, and raise errors when the actual parameters differ from
    the expected.
    """

    def __init__(self, client, use_stubs=True):
        """
        Initializes the object with a specific client and configures it for
        stubbing or AWS passthrough.

        :param client: A Boto 3 Amazon S3 Vectors client.
        :param use_stubs: When True, use stubs to intercept requests. Otherwise,
                          pass requests through to AWS.
        """
        super().__init__(client, use_stubs)

    def stub_list_vector_buckets(
        self,
        buckets: list,
        next_token: Optional[str] = None,
        request_token: Optional[str] = None,
        error_code: Optional[str] = None,
    ) -> None:
        expected_params = {}
        if request_token is not None:
            expected_params["nextToken"] = request_token
        response = {"vectorBuckets": buckets}
        if next_token is not None:
            response["nextToken"] = next_token
        self._stub_bifurcator(
            "list_vector_buckets", expected_params, response, error_code=error_code
        )

    def stub_create_vector_bucket(
        self,
        vector_bucket_name: str,
        vector_bucket_arn: str,
        error_code: Optional[str] = None,
    ) -> None:
        expected_params = {"vectorBucketName": vector_bucket_name}
        response = {"vectorBucketArn": vector_bucket_arn}
        self._stub_bifurcator(
            "create_vector_bucket", expected_params, response, error_code=error_code
        )

    def stub_put_vector_bucket_default_index_mode(
        self,
        vector_bucket_name: str,
        default_index_mode: str,
        error_code: Optional[str] = None,
    ) -> None:
        expected_params = {
            "vectorBucketName": vector_bucket_name,
            "defaultIndexMode": default_index_mode,
        }
        self._stub_bifurcator(
            "put_vector_bucket_default_index_mode",
            expected_params,
            {},
            error_code=error_code,
        )

    def stub_create_index(
        self,
        vector_bucket_name: str,
        index_name: str,
        data_type: str,
        dimension: int,
        distance_metric: str,
        index_arn: str,
        non_filterable_metadata_keys: Optional[list] = None,
        error_code: Optional[str] = None,
    ) -> None:
        expected_params = {
            "vectorBucketName": vector_bucket_name,
            "indexName": index_name,
            "dataType": data_type,
            "dimension": dimension,
            "distanceMetric": distance_metric,
        }
        if non_filterable_metadata_keys is not None:
            expected_params["metadataConfiguration"] = {
                "nonFilterableMetadataKeys": non_filterable_metadata_keys
            }
        response = {"indexArn": index_arn}
        self._stub_bifurcator(
            "create_index", expected_params, response, error_code=error_code
        )

    def stub_get_index(
        self,
        vector_bucket_name: str,
        index_name: str,
        index: dict,
        error_code: Optional[str] = None,
    ) -> None:
        expected_params = {
            "vectorBucketName": vector_bucket_name,
            "indexName": index_name,
        }
        response = {"index": index}
        self._stub_bifurcator(
            "get_index", expected_params, response, error_code=error_code
        )

    def stub_put_vectors(
        self,
        vector_bucket_name: str,
        index_name: str,
        vectors: list,
        error_code: Optional[str] = None,
    ) -> None:
        expected_params = {
            "vectorBucketName": vector_bucket_name,
            "indexName": index_name,
            "vectors": vectors,
        }
        self._stub_bifurcator("put_vectors", expected_params, {}, error_code=error_code)

    def stub_query_vectors(
        self,
        vector_bucket_name: str,
        index_name: str,
        query_vector: dict,
        top_k: int,
        results: list,
        filter_expression: Optional[Any] = None,
        query_mode: Optional[str] = None,
        return_metadata: bool = False,
        return_distance: bool = False,
        distance_metric: str = "cosine",
        next_token: Optional[str] = None,
        request_token: Optional[str] = None,
        error_code: Optional[str] = None,
    ) -> None:
        expected_params = {
            "vectorBucketName": vector_bucket_name,
            "indexName": index_name,
            "queryVector": query_vector,
            "topK": top_k,
            "returnMetadata": return_metadata,
            "returnDistance": return_distance,
        }
        if filter_expression is not None:
            expected_params["filter"] = filter_expression
        if query_mode is not None:
            expected_params["queryMode"] = query_mode
        if request_token is not None:
            expected_params["nextToken"] = request_token
        response = {"vectors": results, "distanceMetric": distance_metric}
        if next_token is not None:
            response["nextToken"] = next_token
        self._stub_bifurcator(
            "query_vectors", expected_params, response, error_code=error_code
        )

    def stub_update_index_mode(
        self,
        vector_bucket_name: str,
        index_name: str,
        index_mode: str,
        error_code: Optional[str] = None,
    ) -> None:
        expected_params = {
            "vectorBucketName": vector_bucket_name,
            "indexName": index_name,
            "indexMode": index_mode,
        }
        self._stub_bifurcator(
            "update_index_mode", expected_params, {}, error_code=error_code
        )

    def stub_delete_index(
        self,
        vector_bucket_name: str,
        index_name: str,
        error_code: Optional[str] = None,
    ) -> None:
        expected_params = {
            "vectorBucketName": vector_bucket_name,
            "indexName": index_name,
        }
        self._stub_bifurcator(
            "delete_index", expected_params, {}, error_code=error_code
        )

    def stub_delete_vector_bucket(
        self, vector_bucket_name: str, error_code: Optional[str] = None
    ) -> None:
        expected_params = {"vectorBucketName": vector_bucket_name}
        self._stub_bifurcator(
            "delete_vector_bucket", expected_params, {}, error_code=error_code
        )
