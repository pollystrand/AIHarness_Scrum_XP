#!/usr/bin/env python3
"""Export a Claude Code project harness to an isolated, empty destination."""
from __future__ import annotations
import argparse, json, os, posixpath, re, sys, tempfile
from pathlib import Path
from validate import ROLES, SKILLS, DOCS, SAFE_SETTINGS, validate, agent_metadata, parse_settings
LINK = re.compile(r"\[[^\]\n]*\]\(([^)\n]+)\)")
ARCHITECTURE = """# プロジェクトの初期調査ガイド

この出力先プロジェクトの構成・業務・コマンドは、まだ調査していない。元プロダクトの実装や合否を引き継いでいない。

## 最初に確認すること

1. 作業repoのCLAUDE.md、README、ソース配置、依存定義、既存差分を読む。
2. 利用者と主要な業務、公開/非公開の境界、APIと保存先を必要な範囲で調べる。
3. 認証・認可、秘密情報、個人情報、外部送信、DBの境界を特定する。
4. テスト・build・起動コマンドの定義と呼出先を読み、副作用と実行許可を確認する。
5. 調査日、対象commit/差分、根拠ファイル、確認済み/推測/未確認を分けて記録する。

## 記録する場所

プロジェクトへ導入した場合は、この文書を実際の調査結果で更新する。共通ルールを製品固有情報で上書きしない。
既存の構成文書がなければ、許可された範囲で調査メモを作る。存在しないコマンドや未確認の技術スタックを断定しない。
検証の選択は[testing-strategy.md](testing-strategy.md)、権限と委譲は[agent-workflow.md](agent-workflow.md)を参照する。
"""
LESSONS = """# 開発知見の初期記録ガイド

このプロジェクトで実測した知見はまだ記録していない。元プロダクトの障害、commit、テスト結果、業務ルールは移植していない。

## 収集と更新

- 実作業で確認した背景、観測事実、原因、予防策、根拠、適用条件、未解決事項を短く残す。
- 事実と仮説を分け、過去の成功記録を現在の合格として扱わない。
- テスト名だけで副作用を判断せず、DB・実メール・外部APIへの到達を実行前に調べる。
- 実証後に作業repoのこの文書を更新する。
- 生ログ・秘密値・個人情報を保存せず、共有文書に個別案件の情報を混ぜない。
- 安全・品質・権限ルールの改訂は提案として分け、人間承認済みの内容だけ後から適用する。

振り返りの手順は[agent-workflow.md](agent-workflow.md)、検証の証拠は[testing-strategy.md](testing-strategy.md)を参照する。
"""
DECISIONS = """# プロジェクトの設計判断記録

このプロジェクトの採用済み判断はまだ記録していない。基盤を生成したことだけで、元プロダクトの設計・CI・運用を採用済みとしない。

必要な判断だけにID、日付、状態、背景、選択肢、決定、理由、影響、根拠、再検討条件を付ける。
旧判断を消さず後継IDへ結び、プロジェクト固有の判断と汎用的な原則を区別する。
記録は作業repoの既存ADRまたはこの文書へ残す。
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


PORTABLE=("CLAUDE.md","PLANS.md","README.md","CHANGELOG.md","DISTRIBUTION_TERMS.md",".claude/settings.json","tools/ai_harness/validate.py","tools/ai_harness/export.py","tools/ai_harness/metrics.py","examples/harness-check.yml","examples/acceptance_demo/starter/favorites.py","examples/acceptance_demo/evaluate.py")

def source_inputs(root):
    names=list(PORTABLE)+[f"docs/engineering/{n}.md" for n in sorted(DOCS)]+[f".claude/agents/{n}.md" for n in sorted(ROLES)]+[f".claude/skills/{n}/SKILL.md" for n in sorted(SKILLS)]
    raw={n:read_source(root,n) for n in names}
    # Exact reviewed settings and agent metadata. Do not print potentially secret values.
    try:
        if parse_settings(raw[".claude/settings.json"].decode())!=SAFE_SETTINGS: raise ValueError("profile")
        for n in ROLES:
            if agent_metadata(raw[f".claude/agents/{n}.md"].decode())["name"]!=n: raise ValueError("role")
    except (ValueError,KeyError,TypeError) as exc: raise ExportError("settings/agent metadata not within reviewed profile; export refused") from None
    return raw

def build_bundle(root):
    files=source_inputs(root)
    files[".claude/settings.json"]=(json.dumps(SAFE_SETTINGS,indent=2)+"\n").encode()
    files["docs/engineering/architecture.md"]=ARCHITECTURE.encode()
    files["docs/engineering/lessons-learned.md"]=LESSONS.encode()
    files["docs/engineering/decision-log.md"]=DECISIONS.encode()
    for n,data in list(files.items()):
        if n.endswith(".md"): files[n]=generic_markdown(data.decode(),n).encode()
    check_links(files)
    return files

def export_bundle(source,dest):
    source=source.expanduser().resolve(strict=True); dest=destination_path(source,dest)
    files=build_bundle(source)
    # Validate sanitized bundle before touching requested destination.
    with tempfile.TemporaryDirectory(prefix="harness-check-") as td:
        stage=Path(td)
        for n,data in files.items():
            p=stage/n; p.parent.mkdir(parents=True,exist_ok=True); p.write_bytes(data)
        if validate(stage)["errors"]: raise ExportError("sanitized project failed validation")
    dest.mkdir(parents=True,exist_ok=True)
    for n,data in sorted(files.items()):
        p=dest/n; p.parent.mkdir(parents=True,exist_ok=True)
        with p.open("xb") as f: f.write(data)
    return len(files)

def self_test(source):
    original=source_inputs(source)
    marker=b"FAKE_PRIVATE_HISTORY_"+b"SENTINEL"
    with tempfile.TemporaryDirectory(prefix="harness-export-") as td:
        base=Path(td).resolve(); fixture=base/"source"; dest=base/"out"
        for n,data in original.items():
            p=fixture/n; p.parent.mkdir(parents=True,exist_ok=True); p.write_bytes(data)
        for n in ("docs/engineering/architecture.md","docs/engineering/lessons-learned.md","docs/engineering/decision-log.md","docs/engineering/improvement-backlog.md"):
            p=fixture/n; p.write_bytes(p.read_bytes()+b"\n"+marker+b"\n")
        for n in (".env",".claude/settings.local.json",".claude/skills/harness-code-review/private.txt","docs/engineering/metrics/TASK-private.json"):
            p=fixture/n; p.parent.mkdir(parents=True,exist_ok=True); p.write_bytes(marker)
        before={str(p.relative_to(fixture)):p.read_bytes() for p in fixture.rglob("*") if p.is_file()}
        count=export_bundle(fixture,dest)
        assert count==len(original) and not validate(dest)["errors"]
        assert all(marker not in p.read_bytes() for p in dest.rglob("*") if p.is_file())
        assert before=={str(p.relative_to(fixture)):p.read_bytes() for p in fixture.rglob("*") if p.is_file()}
        def refused(target):
            try: export_bundle(fixture,target)
            except ExportError: return
            raise AssertionError("unsafe export was accepted")
        refused(dest); refused(fixture/"child"); refused(base); refused(Path.home()/"harness-test")
        link=base/"link"; link.symlink_to(dest,target_is_directory=True); refused(link)
        p=fixture/".claude/settings.json"; p.write_text('{"env":{"SECRET":"fake"}}'); refused(base/"bad-config"); assert not (base/"bad-config").exists(); p.write_bytes(original[".claude/settings.json"])
        p=fixture/".claude/agents/reviewer.md"; p.write_bytes(p.read_bytes().replace(b"Read, Grep, Glob",b"Read, Write")); refused(base/"bad-role"); p.write_bytes(original[".claude/agents/reviewer.md"])
        p=fixture/"docs/engineering/improvement-backlog.md"; p.write_text(p.read_text().replace("## 今回の改善記録","## changed")); refused(base/"bad-history")
    print(f"PASS: project export, allowlist, history reset, source unchanged, destination/settings/role rejection ({count} files)")

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument("--source",type=Path,default=Path(__file__).resolve().parents[2]); p.add_argument("--layout",choices=["project"],default="project"); p.add_argument("--dest",type=Path); p.add_argument("--self-test",action="store_true"); a=p.parse_args()
    try:
        if a.self_test: self_test(a.source)
        elif a.dest: print(f"Exported {export_bundle(a.source,a.dest)} files. No installation performed.")
        else: p.error("--dest is required unless --self-test is used")
    except (ExportError,OSError,ValueError) as e: p.exit(1,f"Export refused: {e}\n")
if __name__=="__main__": main()
