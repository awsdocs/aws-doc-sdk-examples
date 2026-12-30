# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

"""Tests for the generated-files comparison in pr_review.py. Offline.

Run: cd .tools/scripts && python3 -m pytest test_pr_review_generated.py -v
"""

import io
import json

import pr_review

GENERATED = {
    "specification.md": "# Spec\n",
    "polly_wrapper.py": "a = 1\nb = 2\nc = 3\n",
    "polly_hello.py": "print('hi')\n",
    "polly_gone.py": "x = 1\n",
    "test/conftest.py": "# generated conftest\n",
}
PR_FILES = {
    "python/example_code/polly/polly_wrapper.py": "a = 1\nb = 20\nc = 3\n",
    "python/example_code/polly/polly_hello.py": "print('hi')\n",
    "python/example_code/polly/polly_new.py": "y = 2\n",
    "python/example_code/polly/test/conftest.py": "# edited\n",
    "python/example_code/other/test/conftest.py": "# another one\n",
}


def _write(tmp_path, status="ok", files=None):
    files = GENERATED if files is None else files
    (tmp_path / "manifest.json").write_text(
        json.dumps({"status": status, "files": sorted(files)})
    )
    for relative, text in files.items():
        path = tmp_path / "files" / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)


def test_load_generated_reads_files_listed_in_an_ok_manifest(tmp_path):
    _write(tmp_path)
    files, manifest = pr_review.load_generated(str(tmp_path))
    assert manifest["status"] == "ok" and files == GENERATED


def test_load_generated_returns_nothing_for_other_statuses_and_missing_dirs(tmp_path):
    _write(tmp_path, status="unbound")
    assert pr_review.load_generated(str(tmp_path))[0] == {}
    assert pr_review.load_generated(str(tmp_path / "missing")) == ({}, {})


def test_comparison_lists_unchanged_changed_and_unmatched_files():
    text = pr_review.changes_since_generation(GENERATED, PR_FILES)
    assert "Unchanged since generation (1): polly_hello.py" in text
    assert "Only generated, not in the PR (1): polly_gone.py" in text
    assert "polly_new.py" in text.split("Only in the PR")[1]
    assert "-b = 2" in text and "+b = 20" in text
    assert "specification.md" not in text


def test_files_with_a_repeated_base_name_are_not_paired():
    text = pr_review.changes_since_generation(GENERATED, PR_FILES)
    assert (
        "conftest.py" not in text.split("```diff")[-1]
    )  # ambiguous in the PR, so no diff


def test_no_generated_code_gives_no_section():
    assert pr_review.changes_since_generation({"specification.md": "x"}, PR_FILES) == ""
    assert pr_review.changes_since_generation({}, PR_FILES) == ""


def test_identical_files_say_nothing_differs():
    same = {"a.py": "x = 1\n"}
    text = pr_review.changes_since_generation(same, {"p/a.py": "x = 1\n"})
    assert "No file that exists in both differs." in text


def test_long_diffs_are_truncated():
    old = {"a.py": "".join(f"line {i}\n" for i in range(500))}
    new = {"p/a.py": "".join(f"changed {i}\n" for i in range(500))}
    text = pr_review.changes_since_generation(old, new)
    assert "diff truncated" in text or "(truncated)" in text
    assert len(text) < pr_review.MAX_DIFF_CHARS + 2000


class Runtime:
    def invoke_model(self, modelId, body, contentType):
        self.body = json.loads(body)
        return {"body": io.BytesIO(json.dumps({"content": [{"text": "{}"}]}).encode())}


def test_prompt_gets_the_section_and_the_rules_only_when_there_is_a_section():
    section = pr_review.changes_since_generation(GENERATED, PR_FILES)
    with_section = Runtime()
    pr_review.invoke_claude(
        with_section,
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
        generated_section=section,
    )
    assert pr_review.GENERATED_ADDENDUM in with_section.body["system"]
    assert "Changes since generation" in with_section.body["messages"][0]["content"]

    without = Runtime()
    pr_review.invoke_claude(
        without, "d", "", "c", "g", None, None, "t", "b", False, None, "s"
    )
    assert without.body["system"] == pr_review.REVIEW_CRITERIA


def test_a_renamed_file_is_paired_by_content_and_diffed():
    generated = {
        "polly_wrapper.py": "".join(f"line {i}\n" for i in range(40)) + "old = 1\n"
    }
    pr_files = {
        "p/polly_tagging_wrapper.py": "".join(f"line {i}\n" for i in range(40))
        + "new = 2\n"
    }
    text = pr_review.changes_since_generation(generated, pr_files)
    assert (
        "Renamed by people, paired by content (1): polly_wrapper.py -> polly_tagging_wrapper.py"
        in text
    )
    assert "-old = 1" in text and "+new = 2" in text
    assert "Only generated, not in the PR (0)" in text


def test_unlike_files_are_not_paired_as_a_rename():
    generated = {"a_wrapper.py": "".join(f"alpha {i}\n" for i in range(40))}
    pr_files = {"p/b_other.py": "".join(f"omega {i * 7}\n" for i in range(40))}
    text = pr_review.changes_since_generation(generated, pr_files)
    assert "Renamed" not in text
    assert "Only generated, not in the PR (1): a_wrapper.py" in text


def test_non_code_files_are_not_reported_as_missing_from_the_pr():
    generated = {
        "a.py": "x = 1\n",
        "requirements.txt": "boto3\n",
        "m_metadata.yaml": "a: b\n",
    }
    text = pr_review.changes_since_generation(generated, {"p/a.py": "x = 1\n"})
    assert "requirements.txt" not in text and "m_metadata.yaml" not in text
    assert "Unchanged since generation (1): a.py" in text


def test_addendum_protects_unchanged_passing_tests_and_non_code_files():
    assert "passed in the" in pr_review.GENERATED_ADDENDUM
    assert "Only code files are compared" in pr_review.GENERATED_ADDENDUM


def test_addendum_does_not_let_the_review_call_passing_tests_broken():
    assert "do not call a unit test broken" in pr_review.GENERATED_ADDENDUM
