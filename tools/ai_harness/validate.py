#!/usr/bin/env python3
"""Static validation of the single source (src/) and of the four generated bundles. Python 3.11+, stdlib only."""
from __future__ import annotations
import argparse, json, re, shutil, sys, tempfile, tomllib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import export as ex  # noqa: E402

CORE_BUDGET = 16000  # bytes of the always-loaded rules file
ALLOWED_TOP = {"manifest.toml", "AGENTS.md", "PLANS.md", "README.md", "CHANGELOG.md", "DISTRIBUTION_TERMS.md"}


def skill_metadata(text: str) -> dict[str, str]:
    """Two single-line plain scalars; deliberately rejects other YAML forms (not a YAML parser)."""
    lines = text.splitlines()
    if not lines or lines[0] != "---" or "---" not in lines[1:]:
        raise ValueError("YAML frontmatter delimiters are missing")
    end = lines.index("---", 1)
    meta: dict[str, str] = {}
    for line in lines[1:end]:
        key, sep, value = line.partition(": ")
        if not sep or key not in {"name", "description"} or key in meta:
            raise ValueError("expected unique name/description plain scalars")
        if (not value.strip() or not value[0].isalpha() or not value.isprintable() or " #" in value
                or ": " in value or value.rstrip().endswith(":")
                or value.strip().lower() in {"true", "false", "null", "yes", "no", "on", "off", "y", "n"}):
            raise ValueError("unsupported or ambiguous YAML scalar; keep metadata on one plain line")
        meta[key] = value
    if set(meta) != {"name", "description"} or not re.fullmatch(r"[a-z][a-z0-9-]{0,63}", meta["name"]):
        raise ValueError("name/description missing or invalid skill identifier")
    if len(meta["description"]) > 1024 or not "\n".join(lines[end + 1:]).strip():
        raise ValueError("description too long or empty Skill body")
    return meta


def agent_metadata(text: str, roles: set[str]) -> dict[str, str]:
    lines = text.splitlines()
    if not lines or lines[0] != "---" or "---" not in lines[1:]:
        raise ValueError("missing agent frontmatter")
    end = lines.index("---", 1)
    meta: dict[str, str] = {}
    for line in lines[1:end]:
        k, sep, v = line.partition(": ")
        if not sep or k in meta or not v.strip():
            raise ValueError("invalid or duplicate agent metadata")
        if k == "description":
            v = json.loads(v)
            if not isinstance(v, str) or not v.strip():
                raise ValueError("invalid description")
        meta[k] = v
    name = meta.get("name")
    if name not in roles or not "\n".join(lines[end + 1:]).strip():
        raise ValueError("unknown agent or empty body")
    profile = next((p for p, (k, v) in ex.CLAUDE_TOOLS.items() if meta.get(k) == v), None)
    key = ex.CLAUDE_TOOLS[profile][0] if profile else None
    if profile is None or set(meta) != {"name", "description", "model", key} or meta["model"] != "inherit":
        raise ValueError("agent metadata differs from reviewed tool profile")
    return meta


def validate_bundle(target: str, files: dict[str, bytes], manifest: dict) -> list[str]:
    errors: list[str] = []
    tool, scope = target.split("-")
    roles, skills = set(manifest["roles"]), set(manifest["skills"])
    got_roles = {Path(n).stem for n in files if re.fullmatch(r"(\.claude/|\.codex/)?agents/[^/]+\.(md|toml)", n)}
    got_skills = {n.split("/")[-2] for n in files if n.endswith("/SKILL.md")}
    if got_roles != roles:
        errors.append(f"{target}: agent set differs from manifest")
    if got_skills != skills:
        errors.append(f"{target}: skill set differs from manifest")
    for n, b in files.items():
        text = b.decode()
        try:
            if n.endswith("/SKILL.md"):
                if skill_metadata(text)["name"] != n.split("/")[-2]:
                    raise ValueError("name mismatch")
            elif re.fullmatch(r"(\.claude/)?agents/[^/]+\.md", n) and tool == "claude":
                if agent_metadata(text, roles)["name"] != Path(n).stem:
                    raise ValueError("name mismatch")
            elif re.fullmatch(r"(\.codex/)?agents/[^/]+\.toml", n) and tool == "codex":
                role = tomllib.loads(text)
                if set(role) != {"name", "description", "developer_instructions"} or role["name"] != Path(n).stem:
                    raise ValueError("role differs from reviewed three-field definition")
        except (ValueError, KeyError, TypeError, json.JSONDecodeError, tomllib.TOMLDecodeError) as e:
            errors.append(f"{target}:{n}: {e}")
        if n.endswith((".md", ".toml", ".json")) and re.search(r"/Users/|/home/[^/]+/", text):
            errors.append(f"{target}:{n}: absolute user path")
        if n.endswith((".md", ".toml")) and re.search(r"<!--(if|endif)|\{\{[A-Z_]+\}\}", text):
            errors.append(f"{target}:{n}: unresolved template syntax")
    core = files.get("AGENTS.md")
    if core is None or len(core) > CORE_BUDGET:
        errors.append(f"{target}: AGENTS.md missing or exceeds {CORE_BUDGET} bytes")
    thin = files.get("CLAUDE.md")
    if (tool == "claude") != (thin is not None) or (thin is not None and thin != ex.THIN_CLAUDE.encode()):
        errors.append(f"{target}: CLAUDE.md must exist only for claude bundles and only import AGENTS.md")
    if scope == "global" and files.get("skills/_shared/AGENTS.md") != core:
        errors.append(f"{target}: linked core copy differs from AGENTS.md")
    cfg = {"claude-project": ".claude/settings.json", "claude-global": "settings.fragment.json",
           "codex-project": ".codex/config.toml", "codex-global": "config.fragment.toml"}[target]
    want = (json.dumps(ex.SAFE_SETTINGS, indent=2) + "\n").encode() if tool == "claude" else ex.SAFE_CONFIG_TEXT.encode()
    if files.get(cfg) != want:
        errors.append(f"{target}: {cfg} differs from reviewed profile")
    hooks = files.get("hooks.fragment.json")
    if (tool == "claude") != (hooks is not None) or (hooks is not None and json.loads(hooks) != ex.HOOKS_FRAGMENT[scope]):
        errors.append(f"{target}: hooks.fragment.json must exist only for claude bundles and match the reviewed fragment")
    if tool == "claude" and ".claude/settings.json" in files and b"hooks" in files[".claude/settings.json"]:
        errors.append(f"{target}: hooks must not be enabled in the reviewed settings profile")
    try:
        ex.check_links(files)
    except ex.ExportError as e:
        errors.append(f"{target}: {e}")
    return errors


def validate(src: Path, dist: Path | None = None) -> dict:
    errors: list[str] = []
    try:
        manifest = ex.load_manifest(src)
    except (ex.ExportError, tomllib.TOMLDecodeError) as e:
        return {"status": "FAIL", "errors": [str(e)]}
    listed = set(ALLOWED_TOP) | {f"roles/{n}.toml" for n in manifest["roles"]} | {"roles/_contracts.toml"}
    listed |= {f"skills/{n}/SKILL.md" for n in manifest["skills"]}
    listed |= {f"docs/{n}.md" for n in manifest["docs"] + manifest["templates"]} | {f"files/{n}" for n in manifest["files"] + manifest["claude_files"]}
    present = {p.relative_to(src).as_posix() for p in src.rglob("*") if p.is_file() and p.name != ".DS_Store"}
    errors += [f"missing/empty source: {n}" for n in sorted(listed) if n not in present or not (src / n).read_bytes().strip()]
    errors += [f"unlisted source file (not exported; remove or add to manifest): {n}" for n in sorted(present - listed)]
    reproduced = 0
    for t in ex.TARGETS:
        try:
            first = ex.build_bundle(src, t)
            if first != ex.build_bundle(src, t):
                errors.append(f"{t}: output is not deterministic")
            errors += validate_bundle(t, first, manifest)
            if dist is not None:
                got = {p.relative_to(dist / t).as_posix(): p.read_bytes()
                       for p in (dist / t).rglob("*") if p.is_file() and p.name != ex.MARKER} if (dist / t).is_dir() else None
                if got != first:
                    errors.append(f"{t}: {dist / t} is missing or differs from a fresh generation from src/ (regenerate with export.py)")
                else:
                    reproduced += 1
        except (ex.ExportError, OSError, ValueError, KeyError, tomllib.TOMLDecodeError) as e:
            errors.append(f"{t}: {e}")
    return {"status": "FAIL" if errors else "PASS", "targets": list(ex.TARGETS), "dist_reproduced": reproduced if dist else "NOT CHECKED",
            "errors": errors, "limits": "Static structure, metadata profile, links and reproducibility only; no native CLI invocation."}


def self_test() -> None:
    valid = '---\nname: reviewer\ndescription: "review"\nmodel: inherit\ntools: Read, Grep, Glob\n---\nreview.\n'
    roles = {"reviewer", "developer"}
    assert agent_metadata(valid, roles)["name"] == "reviewer"
    for bad in (valid.replace("Glob", "Write"), valid.replace("model: inherit", "model: x"),
                valid.replace("name: reviewer", "name: other"), valid.replace("review.\n", "")):
        try:
            agent_metadata(bad, roles)
        except ValueError:
            continue
        raise AssertionError("invalid agent accepted")
    assert skill_metadata("---\nname: example\ndescription: Review changes\n---\nInspect.\n")["name"] == "example"
    for bad in ("---\nname: example\ndescription: true\n---\nx\n", "---\nname: Example\ndescription: a\n---\nx\n"):
        try:
            skill_metadata(bad)
        except ValueError:
            continue
        raise AssertionError("invalid skill accepted")
    src = ex.REPO / "src"
    assert not validate(src)["errors"], validate(src)["errors"]
    with tempfile.TemporaryDirectory(prefix="harness-validate-") as td:
        base = Path(td).resolve()
        fx = base / "src"
        shutil.copytree(src, fx)
        dist = base / "dist"
        for t in ex.TARGETS:
            ex.export_bundle(fx, dist / t, t)
        assert validate(fx, dist)["status"] == "PASS"
        # tampered bundles are caught by the bundle checks themselves (reason-specific)
        man = ex.load_manifest(fx)
        good = ex.build_bundle(fx, "claude-project")
        def reasons(files, target="claude-project"):
            return " | ".join(validate_bundle(target, files, man))
        assert reasons(good) == ""
        assert "CLAUDE.md" in reasons({**good, "CLAUDE.md": b"# own rules\n"})
        assert "reviewed profile" in reasons({**good, ".claude/settings.json": b'{"env":{"X":"1"}}\n'})
        assert "absolute user path" in reasons({**good, "PLANS.md": good["PLANS.md"] + b"\n/Users/someone/x\n"})
        assert "unresolved template" in reasons({**good, "PLANS.md": good["PLANS.md"] + b"\n{{FOO}}\n"})
        assert "reviewed tool profile" in reasons({**good, ".claude/agents/reviewer.md": good[".claude/agents/reviewer.md"].replace(b"Read, Grep, Glob", b"Read, Write")})
        assert "skill set" in reasons({k: v for k, v in good.items() if "/bug-fix/" not in k})
        assert "exceeds" in reasons({**good, "AGENTS.md": good["AGENTS.md"] + "あ".encode() * 6000})
        gg = ex.build_bundle(fx, "codex-global")
        assert "linked core copy" in reasons({**gg, "skills/_shared/AGENTS.md": b"x"}, "codex-global")
        assert "CLAUDE.md" in reasons({**gg, "CLAUDE.md": ex.THIN_CLAUDE.encode()}, "codex-global")
        assert "hooks.fragment" in reasons({**good, "hooks.fragment.json": b'{"hooks":{}}\n'})
        assert "hooks must not be enabled" in reasons({**good, ".claude/settings.json": good[".claude/settings.json"] + b'"hooks"'})
        # stale dist is detected
        p = dist / "codex-project/AGENTS.md"; p.write_bytes(p.read_bytes() + b"x")
        assert any("differs from a fresh generation" in e for e in validate(fx, dist)["errors"])
        p.write_bytes(p.read_bytes()[:-1])
        # unlisted source file is reported
        (fx / "stray.md").write_text("x")
        assert any("unlisted" in e for e in validate(fx)["errors"])
        (fx / "stray.md").unlink()
        # broken link in source is reported
        s = fx / "skills/bug-fix/SKILL.md"; before = s.read_text(); s.write_text(before + "\n[x](../../missing.md)\n")
        assert validate(fx)["status"] == "FAIL"
        assert any("Unmapped local reference" in e or "Broken reference" in e for e in validate(fx)["errors"])
        s.write_text(before)
        # oversize core is reported
        a = fx / "AGENTS.md"; before = a.read_text(); a.write_text(before + "あ" * 6000)
        assert any("exceeds" in e for e in validate(fx)["errors"])
        a.write_text(before)
        # a missing role is reported
        (fx / "roles/qa.toml").unlink()
        assert any("qa.toml" in e or "Missing source" in e for e in validate(fx)["errors"])
    print("PASS validate self-test: metadata profiles, four bundles reproducible, stale dist / stray file / broken link / oversize core / missing role detected")


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--src", type=Path, default=ex.REPO / "src")
    p.add_argument("--dist", type=Path, help="also verify that this directory's bundles equal a fresh generation from src/")
    p.add_argument("--self-test", action="store_true")
    a = p.parse_args()
    if a.self_test:
        self_test()
    result = validate(a.src.resolve(), a.dist.resolve() if a.dist else None)
    result["self_test"] = "PASS" if a.self_test else "NOT RUN"
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return int(bool(result["errors"]))


if __name__ == "__main__":
    sys.exit(main())
