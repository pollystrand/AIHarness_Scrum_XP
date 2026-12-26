#!/usr/bin/env python3
"""Build the distribution folder (and optional Zip) from dist/ — distributable artifacts only.

    python3 tools/ai_harness/package.py            # release/ai-harness-<version>/
    python3 tools/ai_harness/package.py --zip      # also release/ai-harness-<version>.zip
    python3 tools/ai_harness/package.py --pdf-from PATH   # use a ready PDF instead of rendering with Chrome

Requires python 3.11+ (uses export/validate). The release folder contains only:
  GUIDE.pdf, README.md, install.py, SHA256SUMS, DISTRIBUTION_TERMS.md, CHANGELOG.md, bundles/<4 bundles>
No dev files (legacy, plans, verification records, proposals, git data, caches).
"""
from __future__ import annotations

import argparse
import hashlib
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import export as ex  # noqa: E402
import validate as va  # noqa: E402

REPO = ex.REPO
RELEASE_MARK = ".release-generated"
TARGETS = ("claude-project", "claude-global", "codex-project", "codex-global")
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
FORBIDDEN = (".git", "legacy", "verification-report", "plans", "proposals", "__pycache__", ".DS_Store",
             ".install-state.json", ".harness-install-state.json", ".harness-generated", "release", "decision-log-harness")

START_README = """# AI駆動開発ハーネス {version}

最初に **GUIDE.pdf**（導入・利用ガイド）を読んでください。導入の仕方、メリット、モードの選び方、使い方をまとめています。

## 最短の導入（macOS / Linux、Python 3.9以上。Windows は GUIDE.pdf の付録）

```
mkdir -p ~/Products
unzip ai-harness-{version}.zip -d ~/Products
mv ~/Products/ai-harness-{version} ~/Products/.harness
cd ~/Products/.harness
python3 install.py install            # 試行表示（何も変更しない）
python3 install.py install --apply    # 実行（シンボリックリンクだけを作る）
python3 install.py init-product ~/Products/<製品名> --apply
python3 install.py doctor
```

- 導入後はこのフォルダを移動・削除しないでください（リンクが指しています）。
- 既存ファイルがあると衝突として何もせず中断します。上書きや退避は自動では行いません。
- 取り消し: `python3 install.py uninstall --apply`
- 1つのリポジトリに自己完結で入れたい場合は `bundles/<claude|codex>-project/` を`python3 install.py project <リポジトリ> --tool claude|codex` で入れます。更新も同じコマンドで、育てた記録と自分の編集は保たれます（GUIDE.pdf の4-1）。

## 同梱物

| 名前 | 内容 |
| --- | --- |
| GUIDE.pdf | 導入・利用ガイド |
| install.py | 導入ツール（標準ライブラリのみ） |
| bundles/ | 4種の配布物（claude/codex × project/global） |
| SHA256SUMS | 破損・編集の検出（導入時に自動検証） |
| DISTRIBUTION_TERMS.md | 配布条件の確認事項 |
| CHANGELOG.md | 変更履歴と移行手順 |

制限事項は GUIDE.pdf の「8」を参照してください。
"""


class PackageError(Exception):
    pass


def version() -> str:
    for line in (REPO / "src" / "CHANGELOG.md").read_text(encoding="utf-8").splitlines():
        m = re.match(r"^## (\S+)", line)
        if m:
            return m.group(1)
    raise PackageError("no version heading in src/CHANGELOG.md")


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def render_pdf(html: Path, pdf: Path) -> None:
    if not Path(CHROME).is_file():
        raise PackageError(f"Chrome not found at {CHROME}; render the guide yourself and pass --pdf-from")
    with tempfile.TemporaryDirectory() as prof:
        r = subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                            f"--user-data-dir={prof}", f"--print-to-pdf={pdf}", html.as_uri()],
                           capture_output=True, text=True, timeout=120)
    if not pdf.is_file() or pdf.stat().st_size < 5000 or not pdf.read_bytes().startswith(b"%PDF"):
        raise PackageError("PDF rendering failed: " + (r.stderr or "")[-300:])


def build(out_root: Path, make_zip: bool, pdf_from: Path | None) -> Path:
    ver = version()
    dist = REPO / "dist"
    res = va.validate(REPO / "src", dist)
    if res["errors"]:
        raise PackageError("dist is stale or invalid (run export.py then validate.py): " + "; ".join(res["errors"][:2]))
    for t in TARGETS:
        if not (dist / t / "AGENTS.md").is_file():
            raise PackageError(f"dist/{t} missing; run export.py --out dist")
    name = f"ai-harness-{ver}"
    out_root = out_root.resolve()
    if out_root.is_symlink() or Path(os.path.abspath(out_root)) != out_root:
        raise PackageError("release root must not be a symlink")
    if REPO not in out_root.parents and out_root != REPO / "release":
        raise PackageError("release output must be inside the repository (release/)")
    target = out_root / name
    if target.exists():
        if not (target / RELEASE_MARK).is_file():
            raise PackageError(f"{target} exists and is not a generated release; refusing")
        shutil.rmtree(target)
    zpath = out_root / f"{name}.zip"
    target.mkdir(parents=True)
    try:
        # bundles (without generator markers)
        for t in TARGETS:
            shutil.copytree(dist / t, target / "bundles" / t, symlinks=False,
                            ignore=shutil.ignore_patterns(".harness-generated", ".DS_Store", "__pycache__"))
        shutil.copy2(HERE / "install.py", target / "install.py")
        for f in ("DISTRIBUTION_TERMS.md", "CHANGELOG.md"):
            shutil.copy2(REPO / "src" / f, target / f)
        (target / "README.md").write_text(START_README.format(version=ver), encoding="utf-8")
        # guide
        if pdf_from:
            shutil.copy2(pdf_from, target / "GUIDE.pdf")
        else:
            with tempfile.TemporaryDirectory() as td:
                h = Path(td) / "guide.html"
                h.write_text((REPO / "docs" / "guide" / "guide.html").read_text(encoding="utf-8").replace("{{VERSION}}", ver), encoding="utf-8")
                render_pdf(h, target / "GUIDE.pdf")
        # guards
        files = sorted(p for p in target.rglob("*") if p.is_file() or p.is_symlink())
        for p in files:
            rel = p.relative_to(target).as_posix()
            if p.is_symlink():
                raise PackageError(f"symlink in release: {rel}")
            if any(part in FORBIDDEN for part in rel.split("/")):
                raise PackageError(f"dev/forbidden file in release: {rel}")
            if p.suffix in (".md", ".py", ".json", ".toml", ".html", ".yml", ".txt"):
                text = p.read_text(encoding="utf-8", errors="replace")
                if str(REPO) in text or str(Path.home()) in text:
                    raise PackageError(f"local path in release file: {rel}")
        # checksums (everything except the sums file and the marker)
        lines = [f"{sha(p.read_bytes())}  {p.relative_to(target).as_posix()}" for p in files]
        (target / "SHA256SUMS").write_text("\n".join(lines) + "\n", encoding="utf-8")
        (target / RELEASE_MARK).write_text("generated by tools/ai_harness/package.py\n", encoding="utf-8")
        if make_zip:
            if zpath.exists():
                zpath.unlink()
            allf = sorted(p for p in target.rglob("*") if p.is_file() and p.name != RELEASE_MARK)
            with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
                for p in allf:
                    zi = zipfile.ZipInfo(f"{name}/{p.relative_to(target).as_posix()}", date_time=(2026, 1, 1, 0, 0, 0))
                    zi.external_attr = (0o755 if p.name == "install.py" else 0o644) << 16
                    zi.compress_type = zipfile.ZIP_DEFLATED
                    z.writestr(zi, p.read_bytes())
    except Exception:
        shutil.rmtree(target, ignore_errors=True)
        raise
    return target


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, default=REPO / "release")
    ap.add_argument("--zip", action="store_true")
    ap.add_argument("--pdf-from", type=Path)
    a = ap.parse_args(argv)
    try:
        a.out.mkdir(parents=True, exist_ok=True)
        t = build(a.out, a.zip, a.pdf_from)
    except (PackageError, ex.ExportError) as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 2
    print(f"release folder: {t}")
    if a.zip:
        print(f"zip: {t.parent / (t.name + '.zip')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
