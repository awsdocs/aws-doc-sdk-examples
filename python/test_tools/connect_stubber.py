# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

"""
Stub functions that are used by the Amazon Connect unit tests.

When tests are run against an actual AWS account, the stubber class does not
set up stubs and passes all calls through to the Boto 3 client.
"""

from datetime import datetime
from typing import Any, Dict, List, Optional

from botocore.client import BaseClient

from test_tools.example_stubber import ExampleStubber


class ConnectStubber(ExampleStubber):
    """
    A class that implements stub functions used by Amazon Connect unit tests.

    The stubbed functions expect certain parameters to be passed to them as
    part of the tests, and will raise errors when the actual parameters differ from
    the expected.
    """

    def __init__(self, connect_client: BaseClient, use_stubs: bool = True) -> None:
        """
        Initializes the object with a specific client and configures it for
        stubbing or AWS passthrough.

        :param connect_client: A Boto 3 Amazon Connect client.
        :param use_stubs: When True, use stubs to intercept requests. Otherwise,
                          pass requests through to AWS.
        """
        super().__init__(connect_client, use_stubs)

    def stub_list_instances(
        self,
        instances: List[Dict[str, Any]],
        next_token: Optional[str] = None,
        request_token: Optional[str] = None,
        error_code: Optional[str] = None,
    ) -> None:
        """
        Stub the list_instances function.

        :param instances: The instance summaries to return in this page.
        :param next_token: The pagination token to return, if there is another page.
        :param request_token: The pagination token the request is expected to send.
        :param error_code: Simulated error code to raise.
        """
        expected_params = {}
        if request_token is not None:
            expected_params["NextToken"] = request_token
        response = {"InstanceSummaryList": instances}
        if next_token is not None:
            response["NextToken"] = next_token
        self._stub_bifurcator(
            "list_instances", expected_params, response, error_code=error_code
        )

    def stub_describe_contact(
        self,
        instance_id: str,
        contact_id: str,
        contact: Optional[Dict[str, Any]] = None,
        error_code: Optional[str] = None,
    ) -> None:
        """
        Stub the describe_contact function.

        :param instance_id: The expected Amazon Connect instance ID.
        :param contact_id: The expected contact ID.
        :param contact: The Contact object to return.
        :param error_code: Simulated error code to raise.
        """
        expected_params = {"InstanceId": instance_id, "ContactId": contact_id}
        response = {"Contact": contact if contact is not None else {"Id": contact_id}}
        self._stub_bifurcator(
            "describe_contact", expected_params, response, error_code=error_code
        )

    def stub_search_contacts(
        self,
        instance_id: str,
        start_time: datetime,
        end_time: datetime,
        contacts: List[Dict[str, Any]],
        max_results: int = 100,
        time_range_type: str = "INITIATION_TIMESTAMP",
        next_token: Optional[str] = None,
        request_token: Optional[str] = None,
        error_code: Optional[str] = None,
    ) -> None:
        """
        Stub the search_contacts function.

        :param instance_id: The expected Amazon Connect instance ID.
        :param start_time: The expected start of the time range. Can be
                           botocore.stub.ANY when the time is computed at run time.
        :param end_time: The expected end of the time range. Can be
                         botocore.stub.ANY when the time is computed at run time.
        :param contacts: The contact summaries to return in this page.
        :param max_results: The expected page size.
        :param time_range_type: The expected time range type.
        :param next_token: The pagination token to return, if there is another page.
        :param request_token: The pagination token the request is expected to send.
        :param error_code: Simulated error code to raise.
        """
        expected_params = {
            "InstanceId": instance_id,
            "TimeRange": {
                "Type": time_range_type,
                "StartTime": start_time,
                "EndTime": end_time,
            },
            # The wrapper passes PaginationConfig PageSize, which the botocore
            # paginator sends on the wire as MaxResults.
            "MaxResults": max_results,
        }
        if request_token is not None:
            expected_params["NextToken"] = request_token
        response = {"Contacts": contacts}
        if next_token is not None:
            response["NextToken"] = next_token
        self._stub_bifurcator(
            "search_contacts", expected_params, response, error_code=error_code
        )
