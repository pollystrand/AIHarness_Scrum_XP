#!/usr/bin/env python3
"""Python 3.11+ / stdlib only. Checks structure and references, not agent behavior."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import sys
import tempfile

if sys.version_info < (3, 11):
    raise SystemExit("Python 3.11+ required (macOS example: /opt/homebrew/bin/python3).")
import tomllib
from urllib.parse import unquote, urlsplit

ROLES = {
    "analyst", "architect", "developer", "reviewer", "security", "qa",
    "ux-reviewer", "release-reviewer",
}
SKILLS = {
    "development-orchestration", "requirements-analysis", "architecture-design",
    "feature-development", "bug-fix", "code-review", "security-review",
    "test-execution", "ux-review", "seo-review", "release-readiness", "retrospective",
}
DOCS = {
    "development-principles", "architecture", "definition-of-done", "testing-strategy",
    "decision-log", "lessons-learned", "agent-workflow", "reusable-setup", "improvement-backlog",
    "measurement-guide", "acceptance-test", "requirements-traceability", "verification-report",
}
LINK = re.compile(r"(?<!!)\[[^\]\n]+\]\(([^)\n]+)\)")


def reviewed_profile(config: dict) -> bool:
    expected = {
        "sandbox_mode": "workspace-write", "approval_policy": "on-request",
        "agents": {"enabled": True, "max_concurrent_threads_per_session": 3, "max_depth": 1},
    }

    def same(actual, wanted) -> bool:
        if type(actual) is not type(wanted):
            return False
        if isinstance(wanted, dict):
            return actual.keys() == wanted.keys() and all(same(actual[k], v) for k, v in wanted.items())
        return actual == wanted

    return same(config, expected)


def skill_metadata(text: str) -> dict[str, str]:
    """The harness uses two unquoted, single-line scalars starting with a letter.

    This deliberately rejects other YAML forms; it does not pretend to parse all
    YAML. Codex discovery and an actual YAML parser are separate verification.
    """
    lines = text.splitlines()
    if not lines or lines[0] != "---" or "---" not in lines[1:]:
        raise ValueError("YAML frontmatter delimiters are missing")
    end = lines.index("---", 1)
    metadata: dict[str, str] = {}
    for line in lines[1:end]:
        key, separator, value = line.partition(": ")
        if not separator or key not in {"name", "description"} or key in metadata:
            raise ValueError("expected unique name/description plain scalars")
        if (not value.strip() or not value[0].isalpha() or not value.isprintable() or " #" in value
                or ": " in value or value.rstrip().endswith(":")):
            raise ValueError("unsupported YAML scalar; keep metadata on one plain line")
        if value.strip().lower() in {"true", "false", "null", "yes", "no", "on", "off", "y", "n"}:
            raise ValueError("ambiguous YAML scalar; use a descriptive string")
        metadata[key] = value
    if set(metadata) != {"name", "description"}:
        raise ValueError("name and description are required")
    if not re.fullmatch(r"[a-z][a-z0-9-]{0,63}", metadata["name"]):
        raise ValueError("invalid skill identifier")
    if len(metadata["description"]) > 1024:
        raise ValueError("description is too long")
    if not text.split("---", 2)[2].strip():
        raise ValueError("empty Skill body")
    return metadata


def role_metadata(text: str) -> dict:
    role = tomllib.loads(text)
    expected = {"name", "description", "developer_instructions"}
    if set(role) != expected:
        raise ValueError("this harness requires only name, description, developer_instructions")
    if any(not isinstance(role[k], str) or not role[k].strip() for k in expected):
        raise ValueError("role fields must be nonempty strings")
    return role


def link_errors(path: Path, root: Path) -> list[str]:
    # Ignore examples in fenced code; check actual relative Markdown links.
    text = re.sub(r"```[^\n]*\n.*?```", "", path.read_text(), flags=re.S)
    errors = []
    for value in LINK.findall(text):
        target = value.strip().removeprefix("<").removesuffix(">")
        url = urlsplit(target)
        if url.scheme or target.startswith(("#", "/")):
            continue
        resolved = (path.parent / unquote(url.path)).resolve()
        if not resolved.is_relative_to(root.resolve()):
            errors.append(f"{path.relative_to(root)}: link escapes repository: {target}")
        elif not resolved.exists():
            errors.append(f"{path.relative_to(root)}: missing link: {target}")
    return errors


def validate(root: Path) -> dict:
    errors = []
    required = [root / "AGENTS.md", root / "PLANS.md", root / ".codex/config.toml"]
    required += [root / name for name in ("README.md", "CHANGELOG.md", "DISTRIBUTION_TERMS.md",
        "tools/ai_harness/metrics.py", "examples/harness-check.yml",
        "examples/acceptance_demo/starter/favorites.py", "examples/acceptance_demo/evaluate.py")]
    required += [root / f"docs/engineering/{name}.md" for name in sorted(DOCS)]
    required += [root / f".codex/agents/{name}.toml" for name in sorted(ROLES)]
    required += [root / f".agents/skills/{name}/SKILL.md" for name in sorted(SKILLS)]
    for path in required:
        if not path.is_file() or not path.read_text().strip():
            errors.append(f"missing/empty: {path.relative_to(root)}")
    roles = list((root / ".codex/agents").glob("*.toml"))
    skills = list((root / ".agents/skills").glob("*/SKILL.md"))
    if {p.stem for p in roles} != ROLES:
        errors.append("custom role file set differs from the eight intended roles")
    if {p.parent.name for p in skills} != SKILLS:
        errors.append("Skill directory set differs from the twelve intended Skills")
    for path in roles + skills:
        try:
            record = role_metadata(path.read_text()) if path.suffix == ".toml" else skill_metadata(path.read_text())
            expected = path.stem if path.suffix == ".toml" else path.parent.name
            if record["name"] != expected:
                raise ValueError("name differs from intended file/directory identifier")
        except (ValueError, OSError) as exc:
            errors.append(f"{path.relative_to(root)}: {exc}")
    config_path = root / ".codex/config.toml"
    if config_path.is_file():
        try:
            config = tomllib.loads(config_path.read_text())
            if not reviewed_profile(config):
                errors.append("config differs from the reviewed minimal profile; recheck native schema/discovery")
        except ValueError as exc:
            errors.append(f"config TOML: {exc}")
    agents = root / "AGENTS.md"
    if agents.is_file() and len(agents.read_bytes()) > 16000:
        errors.append("root instructions exceed the local 16KB budget; move details to references")
    markdown = [p for p in required if p.suffix == ".md" and p.is_file()]
    markdown += list((root / "docs/engineering/plans").glob("*.md"))
    for path in markdown:
        errors.extend(link_errors(path, root))
    return {"status": "FAIL" if errors else "PASS", "roles": len(roles), "skills": len(skills),
            "markdown_checked": len(markdown), "errors": errors,
            "limits": "Structure/reference checks only; native discovery, delegation and review are separate."}


def self_test() -> None:
    config = 'sandbox_mode="workspace-write"\napproval_policy="on-request"\n[agents]\nenabled=true\nmax_concurrent_threads_per_session=3\nmax_depth=1\n'
    assert reviewed_profile(tomllib.loads(config))
    assert not reviewed_profile(tomllib.loads(config.replace("enabled=true", "enabled=1")))
    assert not reviewed_profile(tomllib.loads(config.replace("max_depth=1", "max_depth=true")))
    assert not reviewed_profile(tomllib.loads(config + 'unknown=true\n'))
    valid = "---\nname: example\ndescription: 必要なときに使用する。\n---\n手順を実行する。\n"
    assert skill_metadata(valid)["name"] == "example"
    bad = [valid.replace("name: example\n", ""), valid.replace("description:", "other:"),
           valid.replace("name: example", "name: EXAMPLE"), valid.replace("---\n手順を実行する。\n", "---\n")]
    bad += [valid.replace("必要なときに使用する。", value)
            for value in ["- item", "# only comment", "true", "null", "123", "test:", "yes", "y",
                          "word:\tvalue", "word\x00value"]]
    for text in bad:
        try:
            skill_metadata(text)
        except ValueError:
            continue
        raise AssertionError("invalid Skill metadata accepted")
    role = 'name="reviewer"\ndescription="独立検査"\ndeveloper_instructions="編集しない"\n'
    assert role_metadata(role)["name"] == "reviewer"
    for text in [role.replace('name="reviewer"\n', ""), role + 'unknown=true\n']:
        try:
            role_metadata(text)
        except ValueError:
            continue
        raise AssertionError("invalid role accepted")
    with tempfile.TemporaryDirectory(prefix="ai-harness-validator-") as temp:
        root = Path(temp)
        doc = root / "doc.md"
        doc.write_text("[missing](missing.md)\n[escape](../elsewhere.md)\n[web](https://example.com)\n")
        assert len(link_errors(doc, root)) == 2
        (root / "missing.md").write_text("exists")
        assert len(link_errors(doc, root)) == 1


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        self_test()
    result = validate(args.root.resolve())
    result["self_test"] = "PASS" if args.self_test else "NOT RUN"
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 1 if result["errors"] else 0


if __name__ == "__main__":
    sys.exit(main())
