# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

"""Tests for api_model_facts.py. Offline: they read the botocore models installed locally.

Run: cd .tools/scripts && python3 -m pytest test_api_model_facts.py -v
"""

import botocore.session
import pytest

import api_model_facts as amf
import pr_review

DIFF = """diff --git a/.doc_gen/metadata/polly_metadata.yaml b/.doc_gen/metadata/polly_metadata.yaml
--- a/.doc_gen/metadata/polly_metadata.yaml
+++ b/.doc_gen/metadata/polly_metadata.yaml
@@ -10,3 +10,12 @@ polly_Hello:
+polly_Scenario:
+  title: Demo
+  synopsis: demo
+  languages:
+    Python:
+      versions:
+        - sdk_version: 3
+          excerpts:
+            - description: Demo.
+              snippet_tags:
+                - python.example_code.polly.Demo
+  services:
+    polly: {PutLexicon, DescribeVoices,
+      GetLexicon}
+    s3: {PutObject}
+    not-a-service: {Whatever}
diff --git a/python/example_code/polly/polly_wrapper.py b/python/example_code/polly/polly_wrapper.py
--- a/python/example_code/polly/polly_wrapper.py
+++ b/python/example_code/polly/polly_wrapper.py
+    services = {NotMetadata, Ignored}
"""


@pytest.fixture(scope="module")
def session():
    return botocore.session.get_session()


def test_metadata_operations_reads_flow_entries_across_lines():
    ops = amf.metadata_operations(DIFF)
    assert ops["polly"] == ["PutLexicon", "DescribeVoices", "GetLexicon"]
    assert ops["s3"] == ["PutObject"]
    assert "not-a-service" in ops


def test_metadata_operations_ignores_other_files():
    diff = DIFF.split("diff --git a/python")[1]
    assert amf.metadata_operations("diff --git a/python" + diff) == {}
    assert amf.metadata_operations("") == {}


def test_facts_come_from_the_model_and_show_types(session):
    text = amf.build_api_facts(DIFF, session)
    assert "### API model facts (botocore " in text
    assert "[polly] (botocore service 'polly')" in text
    # PutLexicon: Name and Content are required strings.
    assert "Name: string (required)" in text
    assert "PutObject" in text and "Bucket: string (required)" in text
    # Unknown services are left out and counted, not described.
    assert "Whatever" not in text
    assert "Operations not found in this model version or not mapped: 1." in text


def test_enum_values_and_map_types_are_labelled(session):
    model = session.get_service_model("polly")
    shape = model.operation_model("DescribeVoices").input_shape
    line = amf._member_line("Engine", shape.members["Engine"], set())
    assert line.startswith("Engine: string (values ")
    assert "neural" in line
    tag_op = [o for o in model.operation_names if o == "TagResource"]
    if tag_op:  # present only in newer SDKs
        tags = model.operation_model("TagResource").input_shape.members["Tags"]
        assert amf._type_label(tags) == "map<string,string>"


def test_no_known_operation_gives_an_empty_section(session):
    diff = DIFF.replace(
        "polly: {PutLexicon, DescribeVoices,\n+      GetLexicon}", "x: {A}"
    )
    assert amf.build_api_facts(diff.replace("s3: {PutObject}", ""), session) == ""
    assert amf.build_api_facts("no metadata here", session) == ""


def test_size_cap(session, monkeypatch):
    monkeypatch.setattr(amf, "MAX_FACTS_CHARS", 300)
    text = amf.build_api_facts(DIFF, session)
    assert "(truncated)" in text


def test_prompt_gets_the_facts_and_the_rules_only_when_present():
    import io
    import json

    class Runtime:
        def invoke_model(self, modelId, body, contentType):
            self.body = json.loads(body)
            return {
                "body": io.BytesIO(json.dumps({"content": [{"text": "{}"}]}).encode())
            }

    with_facts = Runtime()
    pr_review.invoke_claude(
        with_facts,
        "d",
        "",
        "c",
        "g",
        None,
        None,
        "t",
        "b",
        False,
        None,
        "s",
        api_facts="\n### API model facts (botocore 1)\nX\n",
    )
    assert amf.API_FACTS_ADDENDUM in with_facts.body["system"]
    assert (
        "### API model facts (botocore 1)" in with_facts.body["messages"][0]["content"]
    )

    without = Runtime()
    pr_review.invoke_claude(
        without, "d", "", "c", "g", None, None, "t", "b", False, None, "s"
    )
    assert without.body["system"] == pr_review.REVIEW_CRITERIA


def test_addendum_gives_correct_checks_their_own_field():
    assert '"api_shape_checks"' in amf.API_FACTS_ADDENDUM
    assert '"code_matches_model": true' in amf.API_FACTS_ADDENDUM
    assert (
        "do NOT mention it in `summary` or `detailed_review`" in amf.API_FACTS_ADDENDUM
    )
    assert "Do not speculate about which SDK version" in amf.API_FACTS_ADDENDUM
    flat = " ".join(amf.API_FACTS_ADDENDUM.split())
    assert "missing from an operation the facts list" in flat
    assert "the model may be older than that member" in flat


def test_summarize_shape_checks():
    parsed = {
        "api_shape_checks": [
            {"operation": "A", "code_matches_model": True},
            {"operation": "B", "code_matches_model": True},
            {"operation": "C", "code_matches_model": False},
            {"operation": "D"},
            "junk",
        ]
    }
    assert amf.summarize_shape_checks(parsed) == (2, 1)
    assert amf.summarize_shape_checks({}) == (0, 0)
    assert amf.summarize_shape_checks({"api_shape_checks": "x"}) == (0, 0)


def test_metadata_operations_reads_null_valued_entries():
    diff = (
        "+++ b/.doc_gen/metadata/batch_metadata.yaml\n"
        "+  services:\n"
        "+    batch: {DescribeJobs: null, SubmitJob: null}\n"
        "+    s3: {PutObject}\n"
    )
    ops = amf.metadata_operations(diff)
    assert ops == {"batch": ["DescribeJobs", "SubmitJob"], "s3": ["PutObject"]}


ATHENA_DIFF = """+++ b/.doc_gen/metadata/athena_metadata.yaml
@@ -265,3 +265,15 @@
   services:
     athena:
       {
         CreateWorkGroup,
         GetWorkGroup,
         StartQueryExecution,
         GetQueryExecution,
         GetQueryResults,
         ListQueryExecutions,
         CreateNamedQuery,
         GetNamedQuery,
         ListNamedQueries,
         DeleteNamedQuery,
         DeleteWorkGroup,
       }
 athena_CreatePreparedStatement:
"""


def test_the_opening_brace_can_be_on_the_line_after_the_service_id(session):
    # The existing Athena scenario entry in .doc_gen/metadata/athena_metadata.yaml
    ops = amf.metadata_operations(ATHENA_DIFF)
    assert len(ops["athena"]) == 11
    assert ops["athena"][0] == "CreateWorkGroup" and ops["athena"][-1] == "DeleteWorkGroup"
    facts = amf.build_api_facts(ATHENA_DIFF, session)
    assert "StartQueryExecution" in facts and "[athena]" in facts
