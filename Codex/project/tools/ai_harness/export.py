#!/usr/bin/env python3
"""Export a reviewed AI harness into a new, isolated project or global bundle."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import posixpath
import re
import sys
import tempfile

if sys.version_info < (3, 11):
    raise SystemExit("Python 3.11+ required (macOS example: /opt/homebrew/bin/python3).")
import tomllib

ROLES = ("analyst", "architect", "developer", "reviewer", "security", "qa",
         "ux-reviewer", "release-reviewer")
SKILLS = ("development-orchestration", "requirements-analysis", "architecture-design",
          "feature-development", "bug-fix", "code-review", "security-review",
          "test-execution", "ux-review", "seo-review", "release-readiness", "retrospective")
TOOLS = ("tools/ai_harness/export.py", "tools/ai_harness/validate.py",
         "tools/ai_harness/templates/AGENTS.global.md", "examples/harness-check.yml")
PORTABLE = ("README.md", "CHANGELOG.md", "DISTRIBUTION_TERMS.md", "tools/ai_harness/metrics.py",
            "examples/acceptance_demo/starter/favorites.py", "examples/acceptance_demo/evaluate.py")
DOCS = ("development-principles.md", "agent-workflow.md", "testing-strategy.md",
        "definition-of-done.md", "decision-log.md", "reusable-setup.md", "improvement-backlog.md",
        "measurement-guide.md", "acceptance-test.md", "requirements-traceability.md", "verification-report.md")
SAFE_CONFIG = {
    "sandbox_mode": "workspace-write", "approval_policy": "on-request",
    "agents": {"enabled": True, "max_concurrent_threads_per_session": 3, "max_depth": 1},
}
SAFE_CONFIG_TEXT = '''#:schema https://developers.openai.com/codex/config-schema.json
# Reviewed portable profile; model, authentication and MCP settings are not exported.
sandbox_mode = "workspace-write"
approval_policy = "on-request"

[agents]
enabled = true
max_concurrent_threads_per_session = 3
# V1 compatibility only; V2 does not enforce recursion depth through this key.
max_depth = 1
'''
LINK = re.compile(r"\[[^\]\n]*\]\(([^)\n]+)\)")
ARCHITECTURE = """# プロジェクトの初期調査ガイド

この出力先プロジェクトの構成・業務・コマンドは、まだ調査していない。元プロダクトの実装や合否を引き継いでいない。

## 最初に確認すること

1. 作業repoのAGENTS.md、README、ソース配置、依存定義、既存差分を読む。
2. 利用者と主要な業務、公開/非公開の境界、APIと保存先を必要な範囲で調べる。
3. 認証・認可、秘密情報、個人情報、外部送信、DBの境界を特定する。
4. テスト・build・起動コマンドの定義と呼出先を読み、副作用と実行許可を確認する。
5. 調査日、対象commit/差分、根拠ファイル、確認済み/推測/未確認を分けて記録する。

## 記録する場所

プロジェクトへ導入した場合は、この文書を実際の調査結果で更新する。グローバル共有版を使う場合は、作業repoの `docs/engineering/architecture.md` または既存の構成文書へ記録し、共有版を特定プロダクトの情報で上書きしない。
既存の構成文書がなければ、許可された範囲で調査メモを作る。存在しないコマンドや未確認の技術スタックを断定しない。
検証の選択は[testing-strategy.md](testing-strategy.md)、権限と委譲は[agent-workflow.md](agent-workflow.md)を参照する。
"""
LESSONS = """# 開発知見の初期記録ガイド

このプロジェクトで実測した知見はまだ記録していない。元プロダクトの障害、commit、テスト結果、業務ルールは移植していない。

## 収集と更新

- 実作業で確認した背景、観測事実、原因、予防策、根拠、適用条件、未解決事項を短く残す。
- 事実と仮説を分け、過去の成功記録を現在の合格として扱わない。
- テスト名だけで副作用を判断せず、DB・実メール・外部APIへの到達を実行前に調べる。
- プロジェクト版では実証後にこの文書を更新する。グローバル版では作業repoの既存知見文書または `docs/engineering/lessons-learned.md` へ記録する。
- 生ログ・秘密値・個人情報を保存せず、共有文書に個別案件の情報を混ぜない。
- 安全・品質・権限ルールの改訂は提案として分け、人間承認済みの内容だけ後から適用する。

振り返りの手順は[agent-workflow.md](agent-workflow.md)、検証の証拠は[testing-strategy.md](testing-strategy.md)を参照する。
"""
DECISIONS = """# プロジェクトの設計判断記録

このプロジェクトの採用済み判断はまだ記録していない。基盤を生成したことだけで、元プロダクトの設計・CI・運用を採用済みとしない。

必要な判断だけにID、日付、状態、背景、選択肢、決定、理由、影響、根拠、再検討条件を付ける。
旧判断を消さず後継IDへ結び、プロジェクト固有の判断と汎用的な原則を区別する。
グローバル版では作業repoの既存ADRまたは `docs/engineering/decision-log.md` へ記録し、共有版を個別案件の台帳にしない。
安全・品質・権限ルールを弱める改訂は人間の承認なしに採用しない。
判断基準は[development-principles.md](development-principles.md)を参照する。
"""
PROJECT_SECTION = """## 7. プロジェクト層: 現状を調査して適用する

- 構成・業務・コマンド・副作用は[architecture.md](architecture.md)の初期調査を行ってから判断する。
- 元プロダクトの技術、業務、テスト結果をこのプロジェクトの事実として流用しない。
- 実証した注意点のみ[lessons-learned.md](lessons-learned.md)へ記録し、適用条件を示す。

"""


class ExportError(ValueError):
    pass


def read_source(root: Path, relative: str) -> bytes:
    path = root / relative
    if any(p.is_symlink() for p in (path, *path.parents) if p != root.parent):
        raise ExportError(f"Source symlink is not supported: {relative}")
    if not path.is_file():
        raise ExportError(f"Missing source file: {relative}")
    return path.read_bytes()


def parse_toml(content: bytes, label: str) -> dict:
    try:
        return tomllib.loads(content.decode("utf-8"))
    except (UnicodeDecodeError, tomllib.TOMLDecodeError):
        raise ExportError(f"Invalid TOML in {label}; values are not displayed") from None


def same_profile(actual: object, expected: object) -> bool:
    if type(actual) is not type(expected):
        return False
    if isinstance(expected, dict):
        return actual.keys() == expected.keys() and all(
            same_profile(actual[key], value) for key, value in expected.items())
    return actual == expected


def checked_role(content: bytes, name: str) -> dict[str, str]:
    role = parse_toml(content, f"agent {name}")
    fields = {"name", "description", "developer_instructions"}
    if (set(role) != fields or role.get("name") != name or
            any(not isinstance(role.get(key), str) or not role[key].strip() for key in fields)):
        raise ExportError(f"Agent {name} differs from the reviewed three-field definition; values are not displayed")
    return role


def role_toml(role: dict[str, str]) -> bytes:
    # JSON basic strings are TOML-compatible after escaping DEL; omit source comments.
    def quoted(value: str) -> str:
        return json.dumps(value, ensure_ascii=False).replace(chr(127), "\\u007f")
    return ("\n".join(f"{key} = {quoted(role[key])}" for key in
                      ("name", "description", "developer_instructions")) + "\n").encode("utf-8")


def generic_markdown(text: str, relative: str) -> str:
    if relative == "docs/engineering/development-principles.md":
        text = re.sub(r"^## 7\..*?(?=^## 8\.)", PROJECT_SECTION, text,
                      flags=re.MULTILINE | re.DOTALL)
    if relative == "docs/engineering/improvement-backlog.md":
        # Keep the workflow, but never ship the source project's completed work.
        sections = list(re.finditer(r"(?m)^## 今回の改善記録$", text))
        if len(sections) != 1:
            raise ExportError("Backlog requires exactly one canonical history heading; export refused before output")
        text = text[:sections[0].start()]
        text += "## 今回の改善記録\n\n導入先の改善記録はまだない。初回タスクの振り返りで実測した問題だけを追記する。\n"
    return text


def relocate_links(text: str, old: str, new: str, mapping: dict[str, str]) -> str:
    def replace(match: re.Match[str]) -> str:
        target = match.group(1)
        if re.match(r"[a-zA-Z][a-zA-Z0-9+.-]*:", target) or target.startswith("#"):
            return match.group(0)
        path, marker, fragment = target.partition("#")
        key = posixpath.normpath(posixpath.join(posixpath.dirname(old), path))
        if key not in mapping:
            raise ExportError(f"Unmapped local reference in {old}: {target}")
        relocated = posixpath.relpath(mapping[key], posixpath.dirname(new))
        return match.group(0).replace(f"({target})", f"({relocated}{marker}{fragment})")
    return LINK.sub(replace, text)


def check_links(files: dict[str, bytes]) -> None:
    for relative, content in files.items():
        if not relative.endswith(".md"):
            continue
        for target in LINK.findall(content.decode("utf-8")):
            if re.match(r"[a-zA-Z][a-zA-Z0-9+.-]*:", target) or target.startswith("#"):
                continue
            path = target.partition("#")[0]
            resolved = posixpath.normpath(posixpath.join(posixpath.dirname(relative), path))
            if resolved not in files and not any(k.startswith(resolved + "/") for k in files):
                raise ExportError(f"Broken exported reference in {relative}: {target}")


def source_inputs(root: Path, include_tools: bool) -> dict[str, bytes]:
    raw = {name: read_source(root, name) for name in ("AGENTS.md", "PLANS.md", ".codex/config.toml")}
    if not same_profile(parse_toml(raw[".codex/config.toml"], "config"), SAFE_CONFIG):
        raise ExportError("Config differs from the reviewed minimal key/type/value profile; values are not displayed")
    for role in ROLES:
        key = f".codex/agents/{role}.toml"
        raw[key] = read_source(root, key)
        checked_role(raw[key], role)
    for name in DOCS:
        key = f"docs/engineering/{name}"
        raw[key] = read_source(root, key)
    for skill in SKILLS:
        key = f".agents/skills/{skill}/SKILL.md"
        raw[key] = read_source(root, key)
    raw.update({key: read_source(root, key) for key in PORTABLE})
    if include_tools:
        raw.update({key: read_source(root, key) for key in TOOLS})
    return raw


def build_bundle(root: Path, layout: str) -> dict[str, bytes]:
    raw = source_inputs(root, include_tools=layout == "project")
    raw[".codex/config.toml"] = SAFE_CONFIG_TEXT.encode("utf-8")
    raw["docs/engineering/architecture.md"] = ARCHITECTURE.encode()
    raw["docs/engineering/lessons-learned.md"] = LESSONS.encode()
    raw["docs/engineering/decision-log.md"] = DECISIONS.encode()
    if layout == "project":
        mapping = {key: key for key in raw}
    else:
        mapping = {}
        for key in raw:
            if key in PORTABLE:
                mapping[key] = key
            elif key.startswith(".agents/skills/"):
                mapping[key] = key[1:]
            elif key.startswith(".codex/agents/"):
                mapping[key] = key[1:]
            elif key == ".codex/config.toml":
                mapping[key] = "codex/config.fragment.toml"
            else:
                mapping[key] = f"agents/skills/_shared/{key}"
    files = {}
    for old, content in raw.items():
        new = mapping[old]
        if old.endswith(".md"):
            text = generic_markdown(content.decode("utf-8"), old)
            if layout == "global" and old == "docs/engineering/measurement-guide.md":
                text = text.replace("python3 tools/ai_harness/metrics.py quick", "python3 /path/to/metrics.py quick")
            files[new] = relocate_links(text, old, new, mapping).encode("utf-8")
        elif old.startswith(".codex/agents/"):
            role = checked_role(content, Path(old).stem)
            if layout == "global":
                text = role["developer_instructions"]
                text = text.replace(".agents/skills/", "$HOME/.agents/skills/")
                text = text.replace("docs/engineering/", "$HOME/.agents/skills/_shared/docs/engineering/")
                text = text.replace("PLANS.md", "$HOME/.agents/skills/_shared/PLANS.md")
                text = text.replace("リポジトリのAGENTS.md", "作業repoのAGENTS.mdと$HOME/.agents/skills/_shared/AGENTS.md")
                role["developer_instructions"] = text.replace("ここに記す参照パスはリポジトリルート基準。",
                    "共有参照の$HOMEは実行時に展開して読む。CODEX_HOMEや配置先を変更した場合は実際の探索先を確認する。")
            files[new] = role_toml(role)
        else:
            files[new] = content
    if layout == "global":
        files["codex/AGENTS.md"] = read_source(root, "tools/ai_harness/templates/AGENTS.global.md")
        files["agents/skills/_shared/AGENTS.md"] = files["codex/AGENTS.md"]
        for role_name in ROLES:
            role_path = f"codex/agents/{role_name}.toml"
            role = checked_role(files[role_path], role_name)
            role["developer_instructions"] += "共有資料は読取専用。個別記録は親が作業repoへ残す。\n"
            files[role_path] = role_toml(role)
    check_links(files)
    return files


def destination_path(source: Path, destination: Path) -> Path:
    raw = Path(os.path.abspath(destination.expanduser()))
    if any(p.is_symlink() for p in (raw, *raw.parents)):
        raise ExportError("Destination or its ancestor is a symlink; use a real path")
    resolved = raw.resolve()
    home = Path.home().resolve()
    if resolved == home or home in resolved.parents:
        raise ExportError("Direct export into the home directory is forbidden; use a temporary bundle")
    if resolved == source or source in resolved.parents or resolved in source.parents:
        raise ExportError("Destination cannot be the source, its descendant, or its ancestor")
    if resolved.exists() and (not resolved.is_dir() or any(resolved.iterdir())):
        raise ExportError("Destination must be absent or an existing empty directory")
    return resolved


def export_bundle(source: Path, destination: Path, layout: str) -> tuple[Path, int]:
    source = source.expanduser().resolve(strict=True)
    destination = destination_path(source, destination)
    files = build_bundle(source, layout)  # Validate everything before creating output.
    destination.mkdir(parents=True, exist_ok=True)
    for relative, content in sorted(files.items()):
        path = destination / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as output:
            output.write(content)
    return destination, len(files)


def security_self_test(source: Path, base: Path) -> None:
    fixture = base / "fixture-source"
    original = source_inputs(source, include_tools=True)
    marker = ("FAKE_EXPORT_PRIVATE_" + "SENTINEL_20261126").encode()
    original["docs/engineering/improvement-backlog.md"] += b"\n" + marker + b"\n"
    extras = {
        ".agents/skills/unknown-secret/SKILL.md": marker,
        ".agents/skills/code-review/.env": marker,
        ".agents/skills/code-review/resources/private.txt": marker,
        "tools/ai_harness/private.env": marker,
        "docs/engineering/metrics/TASK-private.json": marker,
    }
    for name, body in {**original, **extras}.items():
        path = fixture / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(body)
    for layout in ("project", "global"):
        target = base / f"fixed-allowlist-{layout}"
        export_bundle(fixture, target, layout)
        files = {p.relative_to(target).as_posix(): p.read_bytes()
                 for p in target.rglob("*") if p.is_file()}
        assert not any(marker in body for body in files.values())
        assert len([p for p in files if p.endswith("/SKILL.md")]) == len(SKILLS)
        assert all(name in files for name in PORTABLE)
        assert not any("/metrics/" in name for name in files)
        assert not any("unknown-secret" in p or p.endswith((".env", "private.txt")) for p in files)
    print("PASS fixed allowlist: unknown Skill, .env, resources and extra tools omitted in both layouts")

    backlog_path = fixture / "docs/engineering/improvement-backlog.md"
    backlog = backlog_path.read_bytes()
    heading = "## 今回の改善記録".encode("utf-8")
    variants = (backlog.replace(heading, b"missing-history-heading"),
                backlog.replace(heading, "##  今回の改善記録".encode("utf-8")),
                backlog + b"\n" + heading + b"\n")
    for number, body in enumerate(variants):
        backlog_path.write_bytes(body)
        try:
            for layout in ("project", "global"):
                target = base / f"refused-history-{number}-{layout}"
                try:
                    export_bundle(fixture, target, layout)
                except ExportError as error:
                    assert marker.decode() not in str(error)
                    assert not target.exists()
                else:
                    raise AssertionError("Invalid history boundary accepted")
        finally:
            backlog_path.write_bytes(backlog)
    print("PASS reject missing, changed and duplicate history headings before output in both layouts")

    config_path = fixture / ".codex/config.toml"
    role_path = fixture / ".codex/agents/reviewer.toml"
    config = original[".codex/config.toml"]
    role = original[".codex/agents/reviewer.toml"]
    cases = (
        ("config model", config_path, b'model = "' + marker + b'"\n' + config),
        ("config MCP environment", config_path, config + b'\n[mcp_servers.probe.env]\nTOKEN = "' + marker + b'"\n'),
        ("config unknown key", config_path, b'unreviewed = "' + marker + b'"\n' + config),
        ("config boolean type", config_path, SAFE_CONFIG_TEXT.replace("enabled = true", "enabled = 1").encode()),
        ("config integer type", config_path, SAFE_CONFIG_TEXT.replace("max_depth = 1", "max_depth = true").encode()),
        ("config malformed", config_path, b'model = "' + marker + b'\n'),
        ("role model", role_path, role + b'\nmodel = "' + marker + b'"\n'),
        ("role empty field", role_path, role_toml({**checked_role(role, "reviewer"), "description": ""})),
    )
    for number, (label, path, content) in enumerate(cases):
        path.write_bytes(content)
        try:
            for layout in ("project", "global"):
                target = base / f"refused-input-{number}-{layout}"
                try:
                    export_bundle(fixture, target, layout)
                except ExportError as error:
                    assert marker.decode() not in str(error)
                    assert not target.exists(), "Refused input created partial output"
                else:
                    raise AssertionError(f"Unreviewed input accepted: {label}")
        finally:
            path.write_bytes(config if path == config_path else role)
        print(f"PASS reject {label}: both layouts, no values displayed or partial output")

    # Even comments in reviewed TOML files are not copied to portable output.
    config_path.write_bytes(config + b"\n# " + marker + b"\n")
    role_path.write_bytes(role + b"\n# " + marker + b"\n")
    try:
        for layout in ("project", "global"):
            assert not any(marker in body for body in build_bundle(fixture, layout).values())
    finally:
        config_path.write_bytes(config)
        role_path.write_bytes(role)
    assert all((fixture / name).read_bytes() == body for name, body in {**original, **extras}.items())
    print("PASS canonical config/role omit source comments; controlled fixture restored unchanged")


def self_test(source: Path) -> None:
    source = source.resolve()
    before = {name: hashlib.sha256(body).hexdigest()
              for name, body in source_inputs(source, include_tools=True).items()}
    with tempfile.TemporaryDirectory(prefix="ai-harness-export-", dir=Path(tempfile.gettempdir()).resolve()) as temporary:
        base = Path(temporary)
        for layout in ("project", "global"):
            dest = base / layout
            if layout == "global":
                dest.mkdir()  # Also exercise the existing-empty-directory case.
            _, count = export_bundle(source, dest, layout)
            files = {p.relative_to(dest).as_posix(): p.read_bytes() for p in dest.rglob("*") if p.is_file()}
            check_links(files)
            for name, body in files.items():
                if name.endswith((".md", ".toml")) and not name.startswith("tools/"):
                    assert not re.search(r"/Users/|/home/[^/]+/", body.decode("utf-8")), name
            backlog = next(body.decode("utf-8") for name, body in files.items()
                           if name.endswith("/improvement-backlog.md"))
            assert "IMP-001" not in backlog and "導入先の改善記録はまだない" in backlog
            if layout == "global":
                assert not (dest / "agents/skills/_shared/SKILL.md").exists()
                assert (dest / "codex/config.fragment.toml").is_file()
                assert "../_shared/AGENTS.md" in (dest / "agents/skills/development-orchestration/SKILL.md").read_text()
                for role in ROLES:
                    instruction = tomllib.loads((dest / f"codex/agents/{role}.toml").read_text())["developer_instructions"]
                    assert not re.search(r"(?<!\$HOME/)\.agents/skills/", instruction)
                    for ref in re.findall(r"\$HOME/\.agents/skills/[A-Za-z0-9_./-]+", instruction):
                        assert (dest / ref.replace("$HOME/.agents/", "agents/")).is_file(), ref
            print(f"PASS {layout}: {count} files; references resolve; task history reset")
        security_self_test(source, base)
        def rejected(label: str, target: Path) -> None:
            try:
                export_bundle(source, target, "project")
            except ExportError as error:
                print(f"PASS reject {label}: {error}")
            else:
                raise AssertionError(f"Unsafe destination accepted: {label}")
        rejected("nonempty output", base / "project")
        rejected("source", source)
        rejected("source descendant", source / "must-not-create")
        rejected("source ancestor", source.parent)
        rejected("home", Path.home() / "must-not-create-ai-harness")
        link = base / "linked"
        link.symlink_to(base / "project", target_is_directory=True)
        rejected("symlink destination", link)
        rejected("symlink ancestor", link / "child")
    after = {name: hashlib.sha256(body).hexdigest()
             for name, body in source_inputs(source, include_tools=True).items()}
    if before != after:
        raise AssertionError("Source changed during self-test")
    print("PASS export-source allowlist unchanged (not the entire repository); temporary outputs cleaned; no installation performed")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--layout", choices=("project", "global"))
    parser.add_argument("--dest", type=Path, help="Absent or empty destination outside home and source")
    parser.add_argument("--self-test", action="store_true", help="Exercise both layouts and refusal cases in temporary directories")
    args = parser.parse_args()
    if args.self_test:
        if args.dest or args.layout:
            parser.error("--self-test cannot be combined with --dest or --layout")
    elif args.dest is None or args.layout is None:
        parser.error("--layout and --dest are required unless --self-test is used")
    try:
        if args.self_test:
            self_test(args.source)
        else:
            destination, count = export_bundle(args.source, args.dest, args.layout)
            print(f"Exported {args.layout} bundle: {destination} ({count} files). No installation performed.")
    except (ExportError, OSError, tomllib.TOMLDecodeError) as error:
        parser.exit(1, f"Export refused: {error}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
