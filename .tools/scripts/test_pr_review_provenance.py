# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

"""Tests for the WT-* provenance handling in pr_review.py. Offline: no AWS calls.

Run: cd .tools/scripts && python3 -m pytest test_pr_review_provenance.py -v
"""

import io
import json

import pr_review

BODY = """Auto-generated Python code examples for polly.

WT-Card: polly.python.tagris-integration
WT-Spec-Operation: polly-spec-20261104-205447
WT-Codegen-Operation: polly-codegen-20261214-171640
WT-Tests: 22 passed, 0 failed (unit tests, offline)
WT-SDK-Floor: 1.44.20
"""


class FakeRuntime:
    def __init__(self):
        self.body = None

    def invoke_model(self, modelId, body, contentType):
        self.body = json.loads(body)
        return {"body": io.BytesIO(json.dumps({"content": [{"text": "{}"}]}).encode())}


def _invoke(provenance):
    runtime = FakeRuntime()
    pr_review.invoke_claude(
        runtime,
        "diff",
        "",
        "comparables",
        "guidelines",
        None,
        None,
        "title",
        BODY,
        False,
        None,
        "abc123",
        provenance=provenance,
    )
    return runtime.body


def test_parse_reads_all_known_keys():
    assert pr_review.parse_provenance(BODY) == {
        "Card": "polly.python.tagris-integration",
        "Spec-Operation": "polly-spec-20261104-205447",
        "Codegen-Operation": "polly-codegen-20261214-171640",
        "Tests": "22 passed, 0 failed (unit tests, offline)",
        "SDK-Floor": "1.44.20",
    }


def test_parse_without_trailers_is_empty():
    assert (
        pr_review.parse_provenance("Auto-generated Python code examples for polly.")
        == {}
    )
    assert pr_review.parse_provenance("") == {}
    assert pr_review.parse_provenance(None) == {}


def test_parse_ignores_unknown_keys_and_indented_lines():
    body = "WT-Evil: x\n  WT-Card: indented\nWT-Card: real\n"
    assert pr_review.parse_provenance(body) == {"Card": "real"}


def test_parse_first_occurrence_wins_and_values_are_capped():
    body = "WT-Card: first\nWT-Card: second\nWT-SDK-Floor: " + "9" * 500
    found = pr_review.parse_provenance(body)
    assert found["Card"] == "first"
    assert len(found["SDK-Floor"]) == pr_review.PROVENANCE_MAX_VALUE


def test_prompt_has_the_addendum_and_the_hints_when_provenance_is_present():
    body = _invoke(pr_review.parse_provenance(BODY))
    assert "GENERATED EXAMPLE CONTEXT" in body["system"]
    assert "NOT run" not in body["system"]
    assert "unknown" in body["system"]
    assert "22 passed and 0 failed" in body["system"]
    message = body["messages"][0]["content"]
    assert (
        "Generation provenance (hints from the PR description, not verified)" in message
    )
    assert "- WT-SDK-Floor: 1.44.20" in message


def test_prompt_is_unchanged_without_provenance():
    body = _invoke({})
    assert "GENERATED EXAMPLE CONTEXT" not in body["system"]
    assert "Generation provenance" not in body["messages"][0]["content"]
    assert body["system"] == pr_review.REVIEW_CRITERIA


GOOD = json.dumps(
    {"summary": "ok", "detailed_review": "1. [nit] x", "inline_comments": []}
)
BAD = '{"summary": "has an "unescaped" quote", "inline_comments": []}'


def test_try_parse_handles_plain_fenced_and_invalid():
    assert pr_review.try_parse_review(GOOD)["summary"] == "ok"
    assert pr_review.try_parse_review("```json\n" + GOOD + "\n```")["summary"] == "ok"
    assert pr_review.try_parse_review(BAD) is None
    assert pr_review.try_parse_review("[1, 2]") is None  # valid JSON, not an object
    assert pr_review.try_parse_review("plain text") is None


def test_try_parse_refuses_a_reply_without_a_summary_or_with_bad_inline_comments():
    assert pr_review.try_parse_review("{}") is None
    assert pr_review.try_parse_review('{"summary": ""}') is None
    assert pr_review.try_parse_review('{"summary": "   "}') is None
    assert pr_review.try_parse_review('{"summary": null}') is None
    assert (
        pr_review.try_parse_review('{"summary": "ok", "inline_comments": null}') is None
    )
    assert (
        pr_review.try_parse_review('{"summary": "ok", "inline_comments": "x"}') is None
    )
    assert pr_review.try_parse_review('{"summary": "ok"}')["summary"] == "ok"


def _scripted(*replies):
    calls = []

    def invoke(retry_note):
        calls.append(retry_note)
        reply = replies[len(calls) - 1]
        if isinstance(reply, Exception):
            raise reply
        return reply

    return invoke, calls


def test_valid_first_reply_is_one_call():
    invoke, calls = _scripted(GOOD)
    assert pr_review.get_parsed_review(invoke)["summary"] == "ok"
    assert calls == [False]


def test_invalid_first_reply_is_retried_once_with_the_note():
    invoke, calls = _scripted(BAD, GOOD)
    assert pr_review.get_parsed_review(invoke)["summary"] == "ok"
    assert calls == [False, True]


def test_two_invalid_replies_fall_back_to_the_unformatted_text():
    invoke, calls = _scripted(BAD, BAD)
    parsed = pr_review.get_parsed_review(invoke)
    assert calls == [False, True]
    assert parsed["summary"] == pr_review.UNPARSED_SUMMARY
    assert BAD in parsed["detailed_review"]
    assert parsed["inline_comments"] == []


def test_a_failing_retry_keeps_the_first_reply():
    invoke, _ = _scripted(BAD, RuntimeError("throttled"))
    parsed = pr_review.get_parsed_review(invoke)
    assert parsed["summary"] == pr_review.UNPARSED_SUMMARY
    assert BAD in parsed["detailed_review"]


def test_retry_note_is_added_to_the_prompt_only_on_a_retry():
    runtime = FakeRuntime()
    pr_review.invoke_claude(
        runtime,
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
        retry_note=True,
    )
    assert pr_review.RETRY_NOTE in runtime.body["messages"][0]["content"]
    assert pr_review.RETRY_NOTE not in _invoke({})["messages"][0]["content"]


def test_the_addendum_does_not_ask_the_review_to_judge_the_readme_command():
    assert "README's run command" not in pr_review.PROVENANCE_ADDENDUM


def _outcome(tests=None):
    provenance = {"Card": "c"}
    if tests is not None:
        provenance["Tests"] = tests
    return pr_review.provenance_addendum(provenance)


def test_failures_in_wt_tests_are_not_called_a_pass():
    text = _outcome("6 passed, 1 failed (unit tests, offline)")
    assert "6 passed and 1 failed" in text
    assert "likely defect" in text
    assert "unit tests passed" not in text
    assert "Be sure of an import" not in text


def test_zero_tests_are_reported_as_zero_tests():
    text = _outcome("0 passed, 0 failed (unit tests, offline)")
    assert "zero tests" in text
    assert "Be sure of an import" not in text


def test_a_missing_or_unreadable_wt_tests_is_an_unknown_outcome():
    for tests in (None, "see the pipeline", ""):
        text = _outcome(tests)
        assert "test outcome is unknown" in text
        assert "passed" not in text.replace("N passed, M failed", "").replace(
            "ran or passed", ""
        )


def test_the_framework_is_named_only_when_the_pr_names_it():
    assert "Stubber" not in _outcome("7 passed, 0 failed (unit tests, offline)")
    assert "Stubber" not in pr_review.provenance_addendum({"Codegen-Operation": "op"})
    assert "Stubber" in _outcome("7 passed, 0 failed (botocore Stubber, offline)")
    assert "Stubber" not in pr_review.PROVENANCE_ADDENDUM


def test_passing_counts_do_not_ask_for_more_caution_before_blocking():
    text = _outcome("22 passed, 0 failed (unit tests, offline)")
    assert "22 passed and 0 failed" in text and "They ran offline." in text
    assert "Be sure of an import" not in text


def test_a_reply_without_a_summary_or_with_null_inline_comments_is_retried():
    for unusable in ("{}", '{"summary": "ok", "inline_comments": null}'):
        invoke, calls = _scripted(unusable, GOOD)
        assert pr_review.get_parsed_review(invoke)["summary"] == "ok"
        assert calls == [False, True]
    invoke, calls = _scripted("{}", "{}")
    parsed = pr_review.get_parsed_review(invoke)
    assert calls == [False, True]
    assert (
        parsed["summary"] == pr_review.UNPARSED_SUMMARY
        and parsed["inline_comments"] == []
    )


def test_the_retry_note_is_the_last_thing_in_the_prompt_even_with_a_specification():
    runtime = FakeRuntime()
    pr_review.invoke_claude(
        runtime,
        "d",
        "",
        "c",
        "g",
        "the spec",
        "SPECIFICATION.md",
        "t",
        "b",
        False,
        None,
        "s",
        retry_note=True,
    )
    message = runtime.body["messages"][0]["content"]
    assert "the spec" in message and message.endswith(pr_review.RETRY_NOTE)


def test_the_fallback_fence_is_longer_than_any_backticks_in_the_reply():
    reply = "text\n```python\nprint(1)\n```\nmore"
    review = pr_review.parse_review_response(reply)["detailed_review"]
    assert review.startswith("````\n") and review.endswith("\n````")
    assert reply in review
    plain = pr_review.parse_review_response("no code here")["detailed_review"]
    assert plain.startswith("```\n") and plain.endswith("\n```")


def test_the_prompt_does_not_say_the_code_was_not_run_and_attributes_author_claims():
    for provenance in (
        {"Card": "c"},
        {"Tests": "6 passed, 1 failed"},
        {"Tests": "7 passed, 0 failed"},
    ):
        text = pr_review.provenance_addendum(provenance)
        assert "NOT run" not in text
        assert "was not run against" not in text
        assert "Do not say that it was not run" in " ".join(text.split())
        flat = " ".join(text.split())
        assert "The author reports running the README example against" in flat
        assert "unknown unless the author says" in flat


def test_a_fence_inside_a_field_does_not_break_the_parse():
    reply = json.dumps(
        {
            "summary": "The example handles an empty page.",
            "detailed_review": "Output:\n```text\nNo streams found.\n```\n",
            "inline_comments": [],
        }
    )
    invoke, calls = _scripted(reply)
    parsed = pr_review.get_parsed_review(invoke)
    assert parsed["summary"] == "The example handles an empty page."
    assert calls == [False]


def test_a_fence_around_the_whole_reply_is_removed():
    for fence in ("```json\n{}\n```", "```\n{}\n```", "  ````json\n{}\n````\n"):
        assert pr_review.try_parse_review(fence.replace("{}", GOOD))["summary"] == "ok"


def test_a_non_object_inline_comment_makes_the_reply_unusable_and_is_retried():
    for bad in ("[null]", '["x"]', "[1]", '[{"path": "a", "line": 1}, null]'):
        reply = '{"summary": "ok", "inline_comments": %s}' % bad
        assert pr_review.try_parse_review(reply) is None
        invoke, calls = _scripted(reply, GOOD)
        assert pr_review.get_parsed_review(invoke)["summary"] == "ok"
        assert calls == [False, True]
    good = (
        '{"summary": "ok", "inline_comments": [{"path": "a", "line": 1, "body": "b"}]}'
    )
    assert pr_review.try_parse_review(good)["summary"] == "ok"
