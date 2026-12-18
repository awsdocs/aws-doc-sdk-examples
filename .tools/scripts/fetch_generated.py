# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

"""
Fetch the files a pipeline generated for a pull request, for the AI PR review.

A PR that the Weathertop pipeline opens can end its description with a `WT-Codegen-Operation`
line. This script reads that operation's folder from the bucket named in CODELOOM_OPERATIONS_BUCKET,
and writes the files and a `manifest.json` under --out. The review then compares the generated
files with the PR's current files, so it can see what people changed after generation.

The line comes from a description that anyone can edit, so the script treats it as untrusted:
- The ID must match a strict pattern, and only that folder is read.
- The folder is used only when its code files match files of this PR. A folder that does not match
  is discarded without being read further.
- Limits apply to the number and size of files. Only text files are kept.
- Nothing fetched is printed. Workflow logs of a public repository are public.

It never imports or runs the PR's code.
"""

import argparse
import json
import os
import posixpath
import re
import sys

import pr_review

CODEGEN_ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,80}-codegen-\d{8}-\d{6}$")
MAX_FILES = 60
MAX_FILE_BYTES = 200_000
MAX_TOTAL_BYTES = 1_000_000
MIN_MATCH_RATIO = 0.5

CODE_SUFFIXES = (
    ".py",
    ".java",
    ".js",
    ".ts",
    ".cs",
    ".go",
    ".rs",
    ".swift",
    ".rb",
    ".php",
    ".cpp",
    ".h",
    ".kt",
    ".sh",
)
TEXT_SUFFIXES = CODE_SUFFIXES + (
    ".md",
    ".yaml",
    ".yml",
    ".txt",
    ".json",
    ".xml",
    ".toml",
)
SKIP_NAMES = {".save_counts.json", "availability.json"}


def codegen_operation(pr_body):
    """The codegen operation ID from the PR description, or None when absent or malformed."""
    value = pr_review.parse_provenance(pr_body).get("Codegen-Operation")
    return value if value and CODEGEN_ID_RE.match(value) else None


def wanted_objects(op_id, objects):
    """[(relative path, size)] of the objects worth fetching from `objects` ({Key, Size} dicts).

    Keys must sit directly under `op_id/`. Skips folders markers, bookkeeping files, non-text
    files and files over MAX_FILE_BYTES.
    """
    prefix = f"{op_id}/"
    chosen = []
    for obj in objects:
        key, size = obj["Key"], obj["Size"]
        if not key.startswith(prefix) or key.endswith("/"):
            continue
        relative = key[len(prefix) :]
        if ".." in relative.split("/") or posixpath.basename(relative) in SKIP_NAMES:
            continue
        if not relative.endswith(TEXT_SUFFIXES) or size > MAX_FILE_BYTES:
            continue
        chosen.append((relative, size))
    return sorted(chosen)


def matches_pr(relative_paths, pr_files):
    """True when at least MIN_MATCH_RATIO of the generated code files share a name with PR files."""
    generated = {
        posixpath.basename(p)
        for p in relative_paths
        if p.endswith(CODE_SUFFIXES) and "test" not in p.split("/")
    }
    if not generated:
        return False
    pr_names = {posixpath.basename(p) for p in pr_files}
    return len(generated & pr_names) / len(generated) >= MIN_MATCH_RATIO


def fetch(s3, bucket, op_id, pr_files):
    """(status, {relative path: text}). Status is ok, not-found, unbound or too-large."""
    objects = []
    paginator = s3.get_paginator("list_objects_v2")
    for page in paginator.paginate(Bucket=bucket, Prefix=f"{op_id}/"):
        objects.extend(page.get("Contents", []))
        if len(objects) > 500:
            return "too-large", {}
    chosen = wanted_objects(op_id, objects)
    if not chosen:
        return "not-found", {}
    if len(chosen) > MAX_FILES or sum(size for _, size in chosen) > MAX_TOTAL_BYTES:
        return "too-large", {}
    # Decide from the names alone, before any content is read.
    if not matches_pr([relative for relative, _ in chosen], pr_files):
        return "unbound", {}
    files = {}
    for relative, _size in chosen:
        body = s3.get_object(Bucket=bucket, Key=f"{op_id}/{relative}")["Body"].read()
        try:
            files[relative] = body.decode("utf-8")
        except UnicodeDecodeError:
            continue
    return "ok", files


def write_output(out_dir, status, op_id, files):
    """Write the files (only when ok) and a manifest that holds no file content."""
    os.makedirs(out_dir, exist_ok=True)
    if status == "ok":
        for relative, text in files.items():
            path = os.path.join(out_dir, "files", relative)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w", encoding="utf-8") as f:
                f.write(text)
    manifest = {"status": status, "operation": op_id, "files": sorted(files)}
    with open(os.path.join(out_dir, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f)
    return manifest


def main(argv=None, s3=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n", maxsplit=2)[1])
    parser.add_argument(
        "--metadata", required=True, help="metadata.json of the PR data"
    )
    parser.add_argument("--files", required=True, help="pr_files.txt of the PR data")
    parser.add_argument("--out", required=True, help="output directory")
    args = parser.parse_args(argv)

    with open(args.metadata, "r", encoding="utf-8") as f:
        pr_body = json.load(f).get("pr_body", "")
    with open(args.files, "r", encoding="utf-8") as f:
        pr_files = [line.strip() for line in f if line.strip()]

    op_id = codegen_operation(pr_body)
    if not op_id:
        status = (
            "no-trailer"
            if "WT-Codegen-Operation" not in (pr_body or "")
            else "invalid-id"
        )
        write_output(args.out, status, None, {})
        print(f"No generated artifacts to fetch ({status}).")
        return 0

    bucket = os.environ.get("CODELOOM_OPERATIONS_BUCKET", "")
    if not bucket:
        write_output(args.out, "not-configured", op_id, {})
        print("CODELOOM_OPERATIONS_BUCKET is not set.")
        return 0
    if s3 is None:
        import boto3  # pylint: disable=import-outside-toplevel

        s3 = boto3.client("s3")
    try:
        status, files = fetch(s3, bucket, op_id, pr_files)
    except Exception as error:  # noqa: BLE001 - the review must still run
        write_output(args.out, "error", op_id, {})
        print(f"Could not fetch the generated artifacts: {type(error).__name__}")
        return 0
    manifest = write_output(args.out, status, op_id, files)
    print(f"Generated artifacts: {manifest['status']} ({len(manifest['files'])} files)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
