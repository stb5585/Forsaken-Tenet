"""Check explicit current documentation claims against static repository authorities.

Do not import game modules, evaluate expressions, or rewrite documentation.
"""

from __future__ import annotations

import argparse
import ast
import json
import re
import shlex
import tomllib
from pathlib import Path

from tools.repo_health_checks import Finding, outside_fences

ROOT = Path(__file__).resolve().parents[1]
RUNTIME = "tools/runtime_session.py"
RUNTIME_DOC = "docs/RUNTIME_INSPECTION_HARNESS.md"
CAMPAIGN = "tools/campaign_checkpoints.py"
CAMPAIGN_DOC = "docs/CAMPAIGN_CHECKPOINT_HARNESS.md"
ART = "tools/export_runtime_art.py"
ART_DOC = "docs/MOBILE_PLATFORM_ROADMAP.md"
BUDGET = "tools/asset_budget.json"
ROADMAP = "docs/DEVELOPMENT_ROADMAP.md"
PRESENTATION = "docs/PRESENTATION_ASSET_DESIGN_GATES.md"
DIALOGUE_MAP = "src/ui_pygame/assets/player_dialogue/dialogue_art_map.json"
STORY = "src/ui_pygame/gui/story_scene.py"
ENCOUNTERS = "src/core/enemies/encounters.py"
ENCOUNTER_DOC = "docs/MULTI_ENEMY_COMBAT_DESIGN.md"
PROJECT = "pyproject.toml"
CI = ".github/workflows/main.yml"
AGENT = "tools/agent_task_process.py"
AGENT_DOC = "docs/AUTONOMOUS_TASK_EXECUTION.md"
TEST_DOC = "tests/README.md"


def literal(body: list[ast.stmt], name: str, kind: type):
    """Require exactly one simple literal assignment of the expected type."""
    values = []
    for node in body:
        if isinstance(node, ast.Assign):
            targets = node.targets
        elif isinstance(node, ast.AnnAssign):
            targets = [node.target]
        else:
            continue
        if any(isinstance(target, ast.Name) and target.id == name for target in targets):
            values.append(ast.literal_eval(node.value))
    if len(values) != 1 or type(values[0]) is not kind:
        raise ValueError(f"{name} must have exactly one literal {kind.__name__} assignment")
    return values[0]


def positive_int(value):
    if type(value) is not int or value <= 0:
        raise ValueError(f"expected a positive integer, got {value!r}")
    return value


def keys(value, *, allow_empty=False):
    """Require a catalog of unique nonempty strings; sort for order independence."""
    if not value and not allow_empty:
        raise ValueError("catalog must not be empty")
    if any(not isinstance(key, str) or not key for key in value):
        raise ValueError("catalog keys must be nonempty strings")
    if len(set(value)) != len(value):
        raise ValueError("catalog contains duplicate keys")
    return tuple(sorted(value))


class Claims:
    """Collect narrowly scoped claims and their stable diagnostics."""

    def __init__(self, root: Path):
        self.root = root
        self.findings: list[Finding] = []
        self.checked = 0
        self.passed = 0

    def read(self, path: str) -> str:
        try:
            return (self.root / path).read_text(encoding="utf-8")
        except (OSError, UnicodeError) as error:
            raise ValueError(f"{path}: cannot read required input: {error}") from error

    def source(self, path: str) -> list[ast.stmt]:
        return ast.parse(self.read(path), filename=path).body

    def document(self, path: str) -> str:
        # Preserve original line numbers; a fenced example cannot satisfy a current claim.
        text = self.read(path)
        lines = dict(outside_fences(text))
        return "\n".join(lines.get(n, "") for n in range(1, len(text.splitlines()) + 1))

    def compare(self, path, subject, authority, expected, observed, lines=()):
        self.checked += 1
        if observed == expected:
            self.passed += 1
            return
        self.findings.append(
            Finding(
                "doc.semantic_drift",
                "error",
                path,
                subject,
                f"{authority} requires {expected!r}; found {observed!r}.",
                "Reconcile the current documented claim and its authority in the same change; "
                "do not change behavior or relax a gate merely to silence this check.",
                tuple(lines),
            )
        )

    def regex(self, path, subject, authority, pattern, expected, *, document=True):
        text = self.document(path) if document else self.read(path)
        matches = list(re.finditer(pattern, text, re.MULTILINE))
        self.compare(
            path,
            subject,
            authority,
            (str(expected),),
            tuple(match[1] for match in matches),
            (text.count("\n", 0, match.start()) + 1 for match in matches),
        )

    def catalog(self, path, subject, authority, expected, heading, header):
        text = self.document(path)
        # Constrain the catalog to a unique named section, not arbitrary mentions.
        sections = list(re.finditer(heading, text, re.MULTILINE))
        rows = []
        lines = []
        if len(sections) == 1:
            start = sections[0].end()
            section = re.split(r"^## ", text[start:], maxsplit=1, flags=re.MULTILINE)[0]
            for match in re.finditer(r"^\|[ \t]*([^|]+?)[ \t]*\|", section, re.MULTILINE):
                label = match[1]
                if label == header or re.fullmatch(r":?-{3,}:?", label):
                    continue
                code = re.fullmatch(r"`([^`]+)`", label)
                # A plain/malformed extra entry must not silently disappear.
                rows.append(code[1] if code else f"<invalid row: {label}>")
                lines.append(text.count("\n", 0, start + match.start()) + 1)
        self.compare(path, subject, authority, tuple(sorted(expected)), tuple(sorted(rows)), lines)


def runtime(claims: Claims):
    source = claims.source(RUNTIME)

    def number(name):
        return positive_int(literal(source, name, int))

    version = number("VERSION")
    p = RUNTIME_DOC
    claims.regex(p, "replay.version", RUNTIME, r"^## Script contract \(version (\d+)\)$", version)
    scenarios = keys(literal(source, "SCENARIOS", dict))
    claims.catalog(
        p,
        "replay.scenarios",
        RUNTIME,
        scenarios,
        r"^## Starting scenarios$",
        "Scenario",
    )
    validator = [
        node
        for node in source
        if isinstance(node, ast.FunctionDef) and node.name == "validate_script"
    ]
    if len(validator) != 1:
        raise ValueError("expected one validate_script definition")
    operations = keys(literal(validator[0].body, "fields", dict))
    claims.catalog(
        p,
        "replay.operations",
        RUNTIME,
        operations,
        r"^## Script contract \(version \d+\)$",
        "Operation",
    )
    # Compare the actual CI loop as an unordered inventory.
    ci = claims.read(CI)
    loops = list(re.finditer(r"^[ \t]*for scene in ([^;\n]+); do[ \t]*$", ci, re.MULTILINE))
    observed = (
        tuple(sorted(loops[0][1].split())) if len(loops) == 1 else tuple(loop[1] for loop in loops)
    )
    claims.compare(
        CI,
        "replay.ci_scenarios",
        RUNTIME,
        scenarios,
        observed,
        (ci.count("\n", 0, loop.start()) + 1 for loop in loops),
    )
    byte_count = number("MAX_BYTES")
    if byte_count % 1024:
        raise ValueError("replay byte limit is not a whole KiB; update the checked claim's units")
    for subject, pattern, value in (
        ("replay.input_kib", r"([\d,]+) KiB input", f"{byte_count // 1024:,}"),
        ("replay.steps", r"([\d,]+)-step limit", f"{number('MAX_STEPS'):,}"),
        ("replay.frames", r"([\d,]+)-frame upper budget", f"{number('MAX_FRAMES'):,}"),
        (
            "replay.default_timeout",
            r"(\d+)-second default wall deadline",
            number("DEFAULT_TIMEOUT"),
        ),
        (
            "replay.timeout_range",
            r"\((\d+–\d+) seconds,\s*configurable with `--timeout`\)",
            f"{number('MIN_TIMEOUT')}–{number('MAX_TIMEOUT')}",
        ),
        (
            "replay.text_limit",
            r"^\| `text` \| `text` \(1–(\d+) characters\)",
            number("MAX_TEXT_LENGTH"),
        ),
        (
            "replay.width",
            r"^\| `resize` \| `width` \((\d+–\d+)\)",
            f"{number('MIN_WIDTH')}–{number('MAX_WIDTH')}",
        ),
        (
            "replay.height",
            r"^\| `resize` \| .*?`height` \((\d+–\d+)\)",
            f"{number('MIN_HEIGHT')}–{number('MAX_HEIGHT')}",
        ),
    ):
        claims.regex(p, subject, RUNTIME, pattern, value)

    checkpoints = keys(literal(claims.source(CAMPAIGN), "SCENARIOS", tuple))
    claims.catalog(
        CAMPAIGN_DOC,
        "campaign.scenarios",
        CAMPAIGN,
        checkpoints,
        r"^## Scenario Coverage$",
        "Scenario",
    )


def artwork(claims: Claims):
    source = claims.source(ART)
    bounds = literal(source, "RUNTIME_ART_BOUNDS", dict)
    labels = {
        "item_art": "Item art",
        "enemy_combat_sprites": "Enemy combat sprites",
        "player_dialogue": "Full-body player dialogue",
    }
    if set(bounds) != set(labels):
        raise ValueError("runtime art group inventory changed; reconcile documented table labels")
    pairs = [(labels[key], value) for key, value in bounds.items()]
    pairs.append(("Vesperion combat sprite", literal(source, "VESPERION_ART_BOUNDS", tuple)))
    for label, dimensions in pairs:
        if type(dimensions) is not tuple or len(dimensions) != 2:
            raise ValueError(f"{label}: expected a pair of dimensions")
        width, height = map(positive_int, dimensions)
        claims.regex(
            ART_DOC,
            f"art.bounds.{label}",
            ART,
            rf"^\| {re.escape(label)} \| (\d+×\d+) \|$",
            f"{width}×{height}",
        )
    budget = json.loads(claims.read(BUDGET))
    for key, pattern, unit in (
        ("baseline_bytes", r"([\d,]+)-byte baseline", 1),
        ("total_allowance_bytes", r"([\d,]+) MiB aggregate\s+allowance", 1024**2),
        ("per_file_limit_bytes", r"([\d,]+) MiB per-file cap", 1024**2),
    ):
        amount = positive_int(budget[key])
        if amount % unit:
            raise ValueError(f"{key} is not in whole documented units")
        claims.regex(ROADMAP, f"assets.{key}", BUDGET, pattern, f"{amount // unit:,}")
    mapping = json.loads(claims.read(DIALOGUE_MAP))["assets"]
    if type(mapping) is not dict:
        raise ValueError("dialogue art map assets must be an object")
    count = len(keys(mapping))
    claims.regex(
        PRESENTATION,
        "dialogue.appearance_count",
        DIALOGUE_MAP,
        r"All (\d+) playable\s+race, sex, and portrait-variant combinations",
        count,
    )
    claims.regex(
        ROADMAP,
        "dialogue.appearance_count",
        DIALOGUE_MAP,
        r"(\d+) appearance-matched, transparent player dialogue cutouts",
        count,
    )
    maximum = positive_int(literal(claims.source(STORY), "MAX_VISIBLE_PORTRAITS", int))
    claims.regex(
        PRESENTATION,
        "dialogue.visible_cap",
        STORY,
        r"no more than (\d+) existing portraits are staged at once",
        maximum,
    )


def encounters(claims: Claims):
    qualified = keys(
        literal(claims.source(ENCOUNTERS), "QUALIFIED_PILOT3_PAIR_KEYS", tuple), allow_empty=True
    )
    expected = ", ".join(f"`{key}`" for key in qualified) if qualified else "none"
    claims.regex(
        ENCOUNTER_DOC,
        "encounters.qualified_pair_keys",
        ENCOUNTERS,
        r"^Qualified ordinary pair keys: (.+)\.$",
        expected,
    )


def quality(claims: Claims):
    floor = positive_int(
        tomllib.loads(claims.read(PROJECT))["tool"]["coverage"]["report"]["fail_under"]
    )
    for path, pattern in (
        (CI, r"^[ \t]*--cov-fail-under=(\d+(?:\.\d+)?)[ \t]*\\?[ \t]*$"),
        (AGENT, r'^\s*"--cov-fail-under=(\d+(?:\.\d+)?)",\s*$'),
    ):
        claims.regex(
            path,
            "quality.coverage_floor",
            PROJECT,
            pattern,
            floor,
            document=False,
        )
    for path in (AGENT_DOC, TEST_DOC):
        claims.regex(
            path,
            "quality.coverage_floor",
            PROJECT,
            r"(\d+(?:\.\d+)?)% source coverage floor",
            floor,
        )

    targets = keys(literal(claims.source(AGENT), "MYPY_TARGETS", tuple))
    # The documented fenced shell command is itself the declaration here.
    # Read only the unique continued strict-mypy invocation, not arbitrary file mentions.
    for path in (CI, TEST_DOC):
        text = claims.read(path)
        commands = list(
            re.finditer(
                r"^[ \t]*(?:\./\.venv/bin/)?python -m mypy --strict --follow-imports=skip[ \t]+"
                r"((?:[^\n]*\\\n)*[^\n]+)$",
                text,
                re.MULTILINE,
            )
        )
        observed = (
            tuple(sorted(shlex.split(commands[0][1].replace("\\\n", " "))))
            if len(commands) == 1
            else ()
        )
        claims.compare(
            path,
            "quality.strict_mypy_targets",
            AGENT,
            targets,
            observed,
            (text.count("\n", 0, command.start()) + 1 for command in commands),
        )


DOMAINS = (runtime, artwork, encounters, quality)


def collect(root: Path) -> tuple[list[Finding], dict]:
    """Fail closed on unreadable or nonliteral inputs; preserve other domain evidence."""
    claims = Claims(root)
    for domain in DOMAINS:
        try:
            domain(claims)
        except (OSError, ValueError, SyntaxError, TypeError, KeyError) as error:
            claims.findings.append(
                Finding(
                    "doc.semantic_authority",
                    "error",
                    "tools/check_doc_drift.py",
                    domain.__name__,
                    f"Could not complete {domain.__name__} claims: {error}",
                    "Restore a readable, supported authority or update the check with regression evidence.",
                )
            )
    return claims.findings, {
        "semantic_claims_checked": claims.checked,
        "semantic_claims_passed": claims.passed,
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args(argv)
    findings, metrics = collect(ROOT)
    for finding in findings:
        print(f"{finding.path} [{finding.subject}]: {finding.detail}\n  {finding.remediation}")
    print(
        f"Semantic documentation claims: {metrics['semantic_claims_passed']}/{metrics['semantic_claims_checked']} checked claims passed; {len(findings)} errors."
    )
    return int(bool(findings))


if __name__ == "__main__":
    raise SystemExit(main())
