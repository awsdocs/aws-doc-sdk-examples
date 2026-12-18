# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

"""Tests for fetch_generated.py. Offline: a fake S3 client stands in for the bucket.

Run: cd .tools/scripts && python3 -m pytest test_fetch_generated.py -v
"""

import io
import json
import os

import fetch_generated as fg

OP = "polly-codegen-20261214-171640"
BODY = f"Auto-generated Python code examples for polly.\n\nWT-Codegen-Operation: {OP}\n"


class FakeS3:
    """list_objects_v2 and get_object over a {key: bytes} dict. Records every key it reads."""

    def __init__(self, objects):
        self.objects = objects
        self.read = []

    def get_paginator(self, name):
        assert name == "list_objects_v2"
        outer = self

        class Paginator:
            def paginate(self, Bucket, Prefix):  # noqa: N803 - boto3 argument names
                contents = [
                    {"Key": k, "Size": len(v)}
                    for k, v in sorted(outer.objects.items())
                    if k.startswith(Prefix)
                ]
                yield {"Contents": contents} if contents else {}

        return Paginator()

    def get_object(self, Bucket, Key):  # noqa: N803
        self.read.append(Key)
        return {"Body": io.BytesIO(self.objects[Key])}


def _objects(op=OP, extra=None):
    objects = {
        f"{op}/polly_wrapper.py": b"class W: pass\n",
        f"{op}/polly_hello.py": b"print('hi')\n",
        f"{op}/specification.md": b"# Spec\n",
        f"{op}/test/test_polly_wrapper.py": b"def test(): pass\n",
        f"{op}/availability.json": b"{}",
        f"{op}/.save_counts.json": b"{}",
        f"{op}/logo.png": b"\x89PNG",
    }
    objects.update(extra or {})
    return objects


def test_codegen_operation_accepts_only_the_strict_pattern():
    assert fg.codegen_operation(BODY) == OP
    assert fg.codegen_operation("WT-Codegen-Operation: ../other-bucket-key") is None
    assert (
        fg.codegen_operation("WT-Codegen-Operation: polly-spec-20261104-205447") is None
    )
    assert (
        fg.codegen_operation(
            "WT-Codegen-Operation: " + "a" * 200 + "-codegen-20261214-171640"
        )
        is None
    )
    assert fg.codegen_operation("no trailer here") is None


def test_wanted_objects_skips_bookkeeping_binary_and_other_folders():
    objects = [
        {"Key": k, "Size": len(v)}
        for k, v in _objects(extra={"other-codegen-20261214-171640/x.py": b"x"}).items()
    ]
    names = [name for name, _ in fg.wanted_objects(OP, objects)]
    assert names == [
        "polly_hello.py",
        "polly_wrapper.py",
        "specification.md",
        "test/test_polly_wrapper.py",
    ]


def test_wanted_objects_skips_large_files_and_traversal():
    objects = [
        {"Key": f"{OP}/big.py", "Size": fg.MAX_FILE_BYTES + 1},
        {"Key": f"{OP}/../secret.py", "Size": 3},
        {"Key": f"{OP}/ok.py", "Size": 3},
    ]
    assert [n for n, _ in fg.wanted_objects(OP, objects)] == ["ok.py"]


def test_matches_pr_needs_half_of_the_code_files_by_name():
    generated = [
        "polly_wrapper.py",
        "polly_hello.py",
        "specification.md",
        "test/test_x.py",
    ]
    assert fg.matches_pr(
        generated,
        ["python/example_code/polly/polly_wrapper.py", "python/a/polly_hello.py"],
    )
    assert fg.matches_pr(generated, ["x/polly_wrapper.py"])  # 1 of 2 is enough
    assert not fg.matches_pr(generated, ["x/other.py"])
    assert not fg.matches_pr(
        ["specification.md"], ["specification.md"]
    )  # no code files


def test_fetch_ok_reads_only_the_chosen_files():
    s3 = FakeS3(_objects())
    status, files = fg.fetch(s3, "bucket", OP, ["python/polly/polly_wrapper.py"])
    assert status == "ok"
    assert sorted(files) == [
        "polly_hello.py",
        "polly_wrapper.py",
        "specification.md",
        "test/test_polly_wrapper.py",
    ]
    assert f"{OP}/availability.json" not in s3.read and f"{OP}/logo.png" not in s3.read


def test_fetch_unbound_reads_no_content():
    s3 = FakeS3(_objects())
    status, files = fg.fetch(s3, "bucket", OP, ["python/other/unrelated.py"])
    assert (status, files) == ("unbound", {})
    assert s3.read == []


def test_fetch_not_found_and_too_large():
    assert fg.fetch(FakeS3({}), "bucket", OP, ["a.py"]) == ("not-found", {})
    many = {f"{OP}/f{i}.py": b"x" for i in range(fg.MAX_FILES + 1)}
    assert fg.fetch(FakeS3(many), "bucket", OP, ["f1.py"]) == ("too-large", {})


def _run(
    tmp_path,
    body,
    s3=None,
    bucket="bucket",
    files="python/polly/polly_wrapper.py\n",
    monkeypatch=None,
):
    meta = tmp_path / "metadata.json"
    meta.write_text(json.dumps({"pr_body": body}))
    pr_files = tmp_path / "pr_files.txt"
    pr_files.write_text(files)
    out = tmp_path / "out"
    if bucket:
        monkeypatch.setenv("CODELOOM_OPERATIONS_BUCKET", bucket)
    else:
        monkeypatch.delenv("CODELOOM_OPERATIONS_BUCKET", raising=False)
    code = fg.main(
        ["--metadata", str(meta), "--files", str(pr_files), "--out", str(out)], s3=s3
    )
    manifest = json.loads((out / "manifest.json").read_text())
    return code, manifest, out


def test_main_writes_files_and_a_manifest_without_content(
    tmp_path, monkeypatch, capsys
):
    code, manifest, out = _run(
        tmp_path, BODY, FakeS3(_objects()), monkeypatch=monkeypatch
    )
    assert code == 0 and manifest["status"] == "ok" and manifest["operation"] == OP
    assert (out / "files" / "polly_wrapper.py").read_text() == "class W: pass\n"
    assert "class W" not in json.dumps(manifest)
    printed = capsys.readouterr().out
    assert "class W" not in printed and OP not in printed  # nothing fetched is printed


def test_main_without_a_trailer_or_with_a_bad_id(tmp_path, monkeypatch):
    _, manifest, out = _run(
        tmp_path, "plain description", FakeS3(_objects()), monkeypatch=monkeypatch
    )
    assert manifest["status"] == "no-trailer" and not (out / "files").exists()
    _, manifest, _ = _run(
        tmp_path,
        "WT-Codegen-Operation: ../x",
        FakeS3(_objects()),
        monkeypatch=monkeypatch,
    )
    assert manifest["status"] == "invalid-id"


def test_main_without_a_bucket_setting(tmp_path, monkeypatch):
    _, manifest, _ = _run(
        tmp_path, BODY, FakeS3(_objects()), bucket="", monkeypatch=monkeypatch
    )
    assert manifest["status"] == "not-configured"


def test_main_survives_an_s3_error_and_does_not_print_its_text(
    tmp_path, monkeypatch, capsys
):
    class Broken:
        def get_paginator(self, name):
            raise RuntimeError("AccessDenied arn:aws:s3:::secret-bucket")

    code, manifest, _ = _run(tmp_path, BODY, Broken(), monkeypatch=monkeypatch)
    assert code == 0 and manifest["status"] == "error"
    assert "secret-bucket" not in capsys.readouterr().out


def test_output_files_stay_under_the_out_directory(tmp_path, monkeypatch):
    objects = _objects(extra={f"{OP}/sub/dir/deep.py": b"x = 1\n"})
    pr_files = "polly_wrapper.py\npolly_hello.py\n"
    _, _, out = _run(
        tmp_path, BODY, FakeS3(objects), files=pr_files, monkeypatch=monkeypatch
    )
    assert (out / "files" / "sub" / "dir" / "deep.py").exists()
    assert not os.path.exists(tmp_path / "files")
