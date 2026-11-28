#!/usr/bin/env python3
"""Static validation of Claude Code project harness; Python 3.11+, stdlib only."""
from __future__ import annotations
import argparse, json, re, sys, tempfile
from pathlib import Path
from urllib.parse import unquote, urlsplit
if sys.version_info < (3,11):
    raise SystemExit("Python 3.11+ required")
ROLES = {
    "analyst", "architect", "developer", "reviewer", "security", "qa",
    "ux-reviewer", "release-reviewer",
}
SKILLS = {
    "development-orchestration", "requirements-analysis", "architecture-design",
    "feature-development", "bug-fix", "harness-code-review", "security-review",
    "test-execution", "ux-review", "seo-review", "release-readiness", "retrospective",
}
DOCS = {
    "development-principles", "architecture", "definition-of-done", "testing-strategy",
    "decision-log", "lessons-learned", "agent-workflow", "reusable-setup", "improvement-backlog",
    "measurement-guide", "acceptance-test", "requirements-traceability", "verification-report",
}
LINK = re.compile(r"(?<!!)\[[^\]\n]+\]\(([^)\n]+)\)")


SAFE_SETTINGS = {"env":{"CLAUDE_CODE_MAX_CONCURRENT_SUBAGENTS":"3","CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH":"1"}}
READ_ONLY = {"analyst","architect","reviewer"}
NO_DIRECT_EDIT = {"security","ux-reviewer","release-reviewer"}

def expected_tools(name):
    if name in READ_ONLY:
        return "tools", "Read, Grep, Glob"
    return "disallowedTools", ("Agent, Write, Edit, NotebookEdit" if name in NO_DIRECT_EDIT else "Agent")

def agent_metadata(text):
    lines=text.splitlines()
    if not lines or lines[0]!="---" or "---" not in lines[1:]:
        raise ValueError("missing agent frontmatter")
    end=lines.index("---",1); meta={}
    for line in lines[1:end]:
        k,sep,v=line.partition(": ")
        if not sep or k in meta or not v.strip():
            raise ValueError("invalid or duplicate agent metadata")
        if k=="description":
            v=json.loads(v)  # JSON double-quoted scalar is YAML-compatible
            if not isinstance(v,str) or not v.strip(): raise ValueError("invalid description")
        meta[k]=v
    name=meta.get("name")
    if name not in ROLES or not "\n".join(lines[end+1:]).strip():
        raise ValueError("unknown agent or empty body")
    k,v=expected_tools(name)
    if set(meta)!={"name","description","model",k} or meta["model"]!="inherit" or meta[k]!=v:
        raise ValueError("agent metadata differs from reviewed tool profile")
    return meta

def parse_settings(text):
    def unique(pairs):
        d={}
        for k,v in pairs:
            if k in d: raise ValueError("duplicate settings key")
            d[k]=v
        return d
    return json.loads(text, object_pairs_hook=unique)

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


def validate(root):
    errors=[]
    roles=list((root/".claude/agents").glob("*.md")); skills=list((root/".claude/skills").glob("*/SKILL.md"))
    required=["CLAUDE.md","PLANS.md","README.md","CHANGELOG.md","DISTRIBUTION_TERMS.md",".claude/settings.json","tools/ai_harness/validate.py","tools/ai_harness/export.py","tools/ai_harness/metrics.py","examples/harness-check.yml","examples/acceptance_demo/starter/favorites.py","examples/acceptance_demo/evaluate.py"]
    required += [f"docs/engineering/{n}.md" for n in DOCS] + [f".claude/agents/{n}.md" for n in ROLES] + [f".claude/skills/{n}/SKILL.md" for n in SKILLS]
    for name in sorted(required):
        p=root/name
        if not p.is_file() or not p.read_bytes().strip(): errors.append(f"missing/empty: {name}")
    if {p.stem for p in roles}!=ROLES: errors.append("agent set differs from eight intended roles")
    if {p.parent.name for p in skills}!=SKILLS: errors.append("skill set differs from twelve intended skills")
    for p in roles+skills:
        try:
            is_role=p in roles
            m=agent_metadata(p.read_text()) if is_role else skill_metadata(p.read_text())
            if m["name"]!=(p.stem if is_role else p.parent.name): raise ValueError("name mismatch")
        except (ValueError,OSError,KeyError,TypeError) as exc: errors.append(f"{p.relative_to(root)}: {exc}")
    try:
        if parse_settings((root/".claude/settings.json").read_text())!=SAFE_SETTINGS: errors.append("settings differ from reviewed minimal env profile; inspect before export")
    except (OSError,ValueError) as exc: errors.append(f"settings: {exc}")
    if (root/"CLAUDE.md").is_file() and (root/"CLAUDE.md").stat().st_size>16000: errors.append("CLAUDE.md exceeds 16KB local budget")
    markdown=[root/n for n in sorted(required) if n.endswith(".md") and (root/n).is_file()]
    for p in markdown: errors.extend(link_errors(p,root))
    return {"status":"FAIL" if errors else "PASS","roles":len(roles),"skills":len(skills),"markdown_checked":len(markdown),"errors":errors,"limits":"Static project structure and restricted metadata profile only; no native invocation."}

def self_test():
    name="reviewer"
    valid='---\nname: reviewer\ndescription: "review"\nmodel: inherit\ntools: Read, Grep, Glob\n---\nreview.\n'
    assert agent_metadata(valid)["name"]==name
    for bad in [valid.replace("Glob","Write"),valid.replace("model: inherit","model: unknown"),valid.replace("name: reviewer","name: developer"),valid.replace("review.\n","")]:
        try: agent_metadata(bad)
        except ValueError: continue
        raise AssertionError("invalid agent accepted")
    valid_skill="---\nname: example\ndescription: Review changes\n---\nInspect.\n"
    assert skill_metadata(valid_skill)["name"]=="example"
    try: parse_settings('{"env":{},"env":{}}')
    except ValueError: pass
    else: raise AssertionError("duplicate JSON key accepted")
    with tempfile.TemporaryDirectory() as td:
        p=Path(td)/"a.md"; p.write_text("[missing](missing.md)\n[escape](../missing.md)")
        assert len(link_errors(p,Path(td)))==2

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument("--root",type=Path,default=Path(__file__).resolve().parents[2]); p.add_argument("--self-test",action="store_true"); a=p.parse_args()
    if a.self_test: self_test()
    result=validate(a.root.resolve()); result["self_test"]="PASS" if a.self_test else "NOT RUN"; print(json.dumps(result,ensure_ascii=False,indent=2)); return int(bool(result["errors"]))
if __name__=="__main__": sys.exit(main())
