# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

"""
API model facts for the AI PR review.

The reviewer used to assert request and response shapes from memory, and some of those claims
were wrong (for example, that a tagging API takes a list of Key/Value objects when the service
model defines a map). This module reads the real shapes from the botocore service models that
are installed in the review job, for the operations a PR's metadata YAML lists, so the review can
check a claim against the model instead of guessing.

Only the PR's diff text is read. No PR code is imported or run.
"""

import re

MAX_ENUM_VALUES = 12
MAX_MEMBERS = 20
MAX_FACTS_CHARS = 12000

# A flow-style services entry inside a metadata YAML:  polly: {PutLexicon, GetLexicon}
# The braces can span lines, and the opening brace can sit on the line after the service id.
SERVICE_ENTRY_RE = re.compile(r"^[ \t]+([a-z0-9][a-z0-9-]*):\s*\{([^}]*)\}", re.MULTILINE)
OPERATION_RE = re.compile(r"^[A-Za-z][A-Za-z0-9]*$")
METADATA_FILE_RE = re.compile(
    r"^\+\+\+ b/(\.doc_gen/metadata/[^\s]+_metadata\.ya?ml)\s*$"
)


def metadata_operations(diff):
    """{doc-gen service id: [operation names]} from the metadata YAML hunks of a PR diff.

    Reads added and unchanged lines of `.doc_gen/metadata/*_metadata.yaml` files, so an entry that
    the PR did not touch but that sits in a hunk is included too. Order is kept, duplicates are
    dropped.
    """
    fragments = []
    current = None
    for line in diff.splitlines():
        if line.startswith("+++ "):
            current = [] if METADATA_FILE_RE.match(line) else None
            if current is not None:
                fragments.append(current)
            continue
        if line.startswith("--- ") or line.startswith("diff --git"):
            continue
        if current is not None and line[:1] in ("+", " "):
            current.append(line[1:])
    found = {}
    for fragment in fragments:
        text = "\n".join(fragment)
        for service, body in SERVICE_ENTRY_RE.findall(text):
            for token in body.split(","):
                # "Op" or "Op: null" (a YAML flow mapping with an empty value)
                op = token.split(":", 1)[0].strip()
                if OPERATION_RE.match(op) and op not in found.setdefault(service, []):
                    found[service].append(op)
    return found


def _service_index(session):
    """{doc-gen service id: botocore service name} from each model's serviceId and name."""
    index = {}
    for name in session.get_available_services():
        sid = session.get_service_model(name).metadata.get("serviceId", "")
        key = re.sub(r"[^a-z0-9]+", "-", sid.lower()).strip("-")
        if key:
            index.setdefault(key, name)
        index.setdefault(name, name)
    return index


def _type_label(shape):
    """A short label such as 'map<string,string>', 'list<structure>' or 'string'."""
    kind = shape.type_name
    if kind == "map":
        return f"map<{shape.key.type_name},{_type_label(shape.value)}>"
    if kind == "list":
        return f"list<{_type_label(shape.member)}>"
    return kind


def _member_line(name, shape, required):
    notes = []
    if name in required:
        notes.append("required")
    enum = getattr(shape, "enum", None)
    if enum and len(enum) <= MAX_ENUM_VALUES:
        notes.append("values " + "|".join(enum))
    elif enum:
        notes.append(f"{len(enum)} enum values")
    suffix = f" ({', '.join(notes)})" if notes else ""
    return f"{name}: {_type_label(shape)}{suffix}"


def _members(shape):
    """Member lines of a structure shape (at most MAX_MEMBERS), or [] when there are none."""
    if shape is None or shape.type_name != "structure":
        return []
    required = set(shape.required_members)
    lines = [
        _member_line(n, s, required)
        for n, s in list(shape.members.items())[:MAX_MEMBERS]
    ]
    if len(shape.members) > MAX_MEMBERS:
        lines.append(f"... {len(shape.members) - MAX_MEMBERS} more members")
    return lines


def operation_facts(session, service_name, operation):
    """The facts text for one operation, or None when the model does not have it."""
    model = session.get_service_model(service_name)
    if operation not in model.operation_names:
        return None
    op = model.operation_model(operation)
    lines = [f"{operation}"]
    inputs = _members(op.input_shape)
    lines.append("  input: " + ("; ".join(inputs) if inputs else "(none)"))
    outputs = _members(op.output_shape)
    lines.append("  output: " + ("; ".join(outputs) if outputs else "(none)"))
    return "\n".join(lines)


def build_api_facts(diff, session=None):
    """The API facts section for the review prompt, or "" when the diff names no known operation.

    session: a botocore session (injected in tests). Operations the installed models do not know
    are left out and counted, so the section never claims facts it cannot support.
    """
    wanted = metadata_operations(diff)
    if not wanted:
        return ""
    import botocore
    import botocore.session

    session = session or botocore.session.get_session()
    index = _service_index(session)
    blocks = []
    skipped = 0
    for service, operations in wanted.items():
        name = index.get(service)
        if not name:
            skipped += len(operations)
            continue
        lines = []
        for op in operations:
            facts = operation_facts(session, name, op)
            if facts is None:
                skipped += 1
            else:
                lines.append(facts)
        if lines:
            blocks.append(
                f"[{service}] (botocore service '{name}')\n" + "\n".join(lines)
            )
    if not blocks:
        return ""
    text = "\n\n".join(blocks)
    if len(text) > MAX_FACTS_CHARS:
        text = text[:MAX_FACTS_CHARS].rsplit("\n", 1)[0] + "\n... (truncated)"
    note = (
        f"\nOperations not found in this model version or not mapped: {skipped}."
        if skipped
        else ""
    )
    return (
        f"\n### API model facts (botocore {botocore.__version__})\n"
        "Request and response members as the service model defines them, for the operations in "
        "the PR's metadata. Member names are PascalCase here; each SDK adapts the casing.\n\n"
        f"{text}\n{note}\n"
    )


API_FACTS_ADDENDUM = """
API MODEL FACTS: The user message includes request and response members read from the botocore
service model. They are authoritative for the operations they list.
- Do not assert that an API takes a different shape, type or value than the facts show. If your
  memory disagrees with the facts, the facts win.
- Record every check of the code against the facts in a separate JSON field, "api_shape_checks",
  next to "summary" and "detailed_review". One entry per check:
  {"operation": "PutLexicon", "member": "Tags", "code_matches_model": true, "note": "dict for map"}
  Use it for parameter and response shapes, types, required members and enum values.
- Only when a check has "code_matches_model": false, report it as a [blocking] item in
  `detailed_review`. When it is true, do NOT mention it in `summary` or `detailed_review`.
- If an operation or member is not in the facts, you cannot verify it. Say so in `detailed_review`
  instead of marking it blocking. This includes a member the code uses that is missing from an
  operation the facts list: the model may be older than that member, so say it cannot be verified.
- Do not speculate about which SDK version added an operation or member. The PR states its minimum
  version; the facts come from the botocore version in their heading.
"""


def summarize_shape_checks(parsed_review):
    """(matches, mismatches) counts from the review's "api_shape_checks" field; (0, 0) if absent.

    The field is where the model records checks it made against the facts. It is not posted. A
    mismatch is expected to be in `detailed_review` as a [blocking] item too.
    """
    checks = (
        parsed_review.get("api_shape_checks")
        if isinstance(parsed_review, dict)
        else None
    )
    if not isinstance(checks, list):
        return 0, 0
    matches = sum(
        1 for c in checks if isinstance(c, dict) and c.get("code_matches_model") is True
    )
    mismatches = sum(
        1
        for c in checks
        if isinstance(c, dict) and c.get("code_matches_model") is False
    )
    return matches, mismatches
