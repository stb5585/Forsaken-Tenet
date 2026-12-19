"""Strict, versioned independent review response and supervisor-owned verdict."""

from __future__ import annotations

from tools.agent_task_contract import _integer, _list, _object, _string

VERSION = 1
MAX_RESPONSE_BYTES = 128 * 1024
SEVERITIES = ("blocking", "major", "minor")
ASSESSMENTS = ("satisfied", "not_satisfied", "not_assessed")


def criterion_ids(packet):
    return [
        f"{kind}-{index}"
        for kind in ("acceptance", "non_goals")
        for index, _ in enumerate(packet["task"][kind], 1)
    ]


def validate_response(response, packet):
    """Validate shape, coverage, and references; never accept a model verdict."""
    _object(response, ("version", "packet_digest", "summary", "criteria", "findings"), "review")
    if type(response["version"]) is not int or response["version"] != VERSION:
        raise ValueError("Unsupported review version")
    if response["packet_digest"] != packet["digest"]:
        raise ValueError("Response belongs to a different review packet")
    _string(response["summary"], "summary", 2000)
    expected = set(criterion_ids(packet))
    seen = set()
    for item in _list(response["criteria"], "criteria", len(expected), len(expected)):
        _object(item, ("id", "assessment", "rationale"), "criterion")
        identifier = _string(item["id"], "criterion.id", 40)
        if identifier not in expected or identifier in seen:
            raise ValueError("Unexpected or duplicate criterion")
        seen.add(identifier)
        if item["assessment"] not in ASSESSMENTS:
            raise ValueError("Unknown assessment")
        _string(item["rationale"], "criterion.rationale", 2000)
    for item in _list(response["findings"], "findings", 0, 30):
        _object(item, ("severity", "path", "line", "detail", "correction"), "finding")
        if item["severity"] not in SEVERITIES:
            raise ValueError("Unknown finding severity")
        path = _string(item["path"], "finding.path", 240)
        if path not in packet["files"]:
            raise ValueError("Finding must reference an included candidate file")
        _integer(item["line"], "finding.line", 1, max(1, len(packet["files"][path].splitlines())))
        _string(item["detail"], "finding.detail", 2000)
        _string(item["correction"], "finding.correction", 2000)
    return response


def verdict(response):
    """Conservatively classify evidence without conferring approval or merge authority."""
    if any(item["severity"] in ("blocking", "major") for item in response["findings"]) or any(
        item["assessment"] == "not_satisfied" for item in response["criteria"]
    ):
        return "changes_requested"
    if any(item["assessment"] == "not_assessed" for item in response["criteria"]):
        return "needs_human_review"
    return "no_blocking_findings"
