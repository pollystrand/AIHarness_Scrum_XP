#!/usr/bin/env python3
"""Install generated bundles as symlinks, create a product's initial records, check for double-loaded rules.

Default is DRY-RUN: nothing is changed unless --apply is given. Existing files are never overwritten: a conflict
prints the proposed backup path and a diff, then aborts the whole run. Uninstall removes only what this tool created.
Python 3.11+, stdlib only.
"""
from __future__ import annotations
import argparse, difflib, hashlib, json, os, re, shlex, shutil, sys, tempfile
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEV = (HERE / "export.py").is_file()  # inside the development repository; a distributed folder has only this script
if DEV:
    sys.path.insert(0, str(HERE))
    import export as ex  # noqa: E402
    import validate as va  # noqa: E402
    REPO = ex.REPO
    EXPORT_ERRORS: tuple = (ex.ExportError,)
else:
    REPO = HERE
    EXPORT_ERRORS = ()
MARKER = ".harness-generated"
HISTORY_HEADING = "## 今回の改善記録"
HISTORY_STUB = "導入先の改善記録はまだない。初回タスクの振り返りで実測した問題だけを追記する。\n"
STATE_NAME = ".harness-install-state.json"  # lives in the products dir, so replacing the harness folder keeps the uninstall record


def default_dist() -> Path:
    return REPO / "dist" if DEV else HERE / "bundles"
NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*\Z")
CODEX_NOTE = {
    "A": "A: direnv（Windows では起動スクリプト codex-here.ps1）で ~/Products 配下だけ CODEX_HOME を切り替える。CODEX_HOME 配下は別の auth.json・sessions・config.toml になる（既存の ~/.codex は変更しない）。"
         "このツールは auth.json を作成・リンクしない（秘密情報）。新しい CODEX_HOME で `codex login` するか、利用者が自分で扱いを決める。"
         "`direnv allow` は利用者が実行する。Skills は Codex の探索仕様上 ~/.agents/skills（ユーザー全体）に置くため、Skills だけは全体適用になる。",
    "B": "B: ~/Products に独自の目印 `.harness-root` を置き、利用者が ~/.codex/config.toml に project_root_markers = [\".harness-root\"] を手動で追記する。"
         "副作用: `.git` がルート判定から外れるため、~/Products 外のリポジトリではルート検出（AGENTS.md の探索範囲、repo Skills の探索上限）が変わる可能性がある。config.toml はこのツールが編集しない。",
    "C": "C（既定）: ~/.codex/AGENTS.md と ~/.agents/skills へ全体適用する。副作用: ~/Products 以外のすべてのリポジトリ・セッションにも同じ規範が適用される。",
}


class InstallError(ValueError):
    pass


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


IS_WIN = os.name == "nt"


def link_target(p: Path):
    """Target of a symlink (or Windows junction); None when p is not a link."""
    try:
        t = str(os.readlink(p))
    except (OSError, ValueError):
        return None
    return t[4:] if t.startswith("\\\\?\\") else t


def same_target(a: str, b: str) -> bool:
    return os.path.normcase(os.path.normpath(a)) == os.path.normcase(os.path.normpath(b))


def is_link(p: Path) -> bool:
    return p.is_symlink() or link_target(p) is not None


def remove_link(p: Path) -> None:
    try:
        p.unlink()
    except OSError:  # a directory link on Windows is removed with rmdir
        os.rmdir(p)


def make_link(dst: Path, src: Path) -> None:
    try:
        dst.symlink_to(src, target_is_directory=src.is_dir())
    except OSError as e:
        if IS_WIN:
            raise InstallError("Windows refused to create a symbolic link (" + str(e) + "). Turn on Developer Mode "
                               "(Settings > System > For developers) or run this command from an elevated prompt, then re-run.")
        raise


# ---------- plan ----------
def build_plan(tool: str, dist: Path, products: Path, home: Path, codex_mode: str) -> list[dict]:
    ops: list[dict] = []
    if codex_mode == "B" and tool == "both":
        raise InstallError("codex-mode B shares ~/Products/AGENTS.md with Claude Code, but the invocation syntax differs (/skill vs $skill); use --tool codex")

    def link(dst: Path, src: Path):
        ops.append({"kind": "link", "dst": dst, "src": src, "root": products if products in dst.parents else home})

    def bundle(name: str) -> Path:
        b = dist / name
        if not (b / "AGENTS.md").is_file() or (DEV and not (b / MARKER).is_file()):
            raise InstallError(f"{b} is missing" + (f"; run: python3 tools/ai_harness/export.py --out {dist}" if DEV else "; re-extract the Zip"))
        return b
    if tool in ("claude", "both"):
        b = bundle("claude-global")
        link(products / "AGENTS.md", b / "AGENTS.md")
        link(products / "CLAUDE.md", b / "CLAUDE.md")
        for s in sorted((b / "skills").iterdir()):
            link(home / ".claude/skills" / s.name, s)
        for a in sorted((b / "agents").iterdir()):
            link(home / ".claude/agents" / a.name, a)
        link(home / ".claude/tools/ai_harness", b / "tools/ai_harness")
    if tool in ("codex", "both"):
        b = bundle("codex-global")
        for s in sorted((b / "skills").iterdir()):
            link(home / ".agents/skills" / s.name, s)  # repo-level discovery stops at the git root, so Skills are user-level
        agents_home = products / ".codex-home" if codex_mode == "A" else home / ".codex"
        for a in sorted((b / "agents").iterdir()):
            link(agents_home / "agents" / a.name, a)
        # mode A must not touch the real ~/.codex at all
        link((products / ".codex-home" if codex_mode == "A" else home / ".codex") / "tools/ai_harness", b / "tools/ai_harness")
        if codex_mode == "C":
            link(home / ".codex/AGENTS.md", b / "AGENTS.md")
        elif codex_mode == "B":
            link(products / "AGENTS.md", b / "AGENTS.md")
            ops.append({"kind": "file", "dst": products / ".harness-root", "content": b"", "root": products})
        else:
            link(products / ".codex-home/AGENTS.md", b / "AGENTS.md")
            if IS_WIN:
                # no direnv on Windows: a launcher script sets CODEX_HOME for that one codex process only
                home_dir = str(products / ".codex-home")
                if re.search(r"[\x00-\x1f]", home_dir):
                    raise InstallError("products dir contains control characters; choose a plainer path")
                ps = ("# Generated by install.py (codex-mode A). Starts Codex with CODEX_HOME for this process only.\r\n"
                      "$env:CODEX_HOME = '" + home_dir.replace("'", "''") + "'\r\n"
                      "& codex @args\r\n")
                ops.append({"kind": "file", "dst": products / "codex-here.ps1", "root": products,
                            "content": b"\xef\xbb\xbf" + ps.encode("utf-8")})
            else:
                if not re.fullmatch(r"[A-Za-z0-9._/ -]+", str(products)):
                    raise InstallError("products dir contains characters unsafe for an .envrc line; choose a plainer path")
                ops.append({"kind": "file", "dst": products / ".envrc", "root": products,
                            "content": f"export CODEX_HOME={shlex.quote(str(products / '.codex-home'))}\n".encode()})
    for op in ops:
        if not re.fullmatch(r"[A-Za-z0-9._-]+", op["dst"].name) or op["dst"].name in (".", ".."):
            raise InstallError("unsafe destination name")
    seen = set()
    for op in ops:
        if op["dst"] in seen:
            raise InstallError(f"duplicate destination {op['dst']} (choose a single tool for this mode)")
        seen.add(op["dst"])
    return ops


def classify(op: dict) -> tuple[str, str]:
    dst: Path = op["dst"]
    root = op.get("root")
    if root is not None:
        for parent in dst.parents:
            if parent == root or root not in parent.parents:
                break
            if is_link(parent):
                return "CONFLICT", f"parent {parent} is a symlink (links would be written elsewhere)"
            if parent.exists() and not parent.is_dir():
                return "CONFLICT", f"parent {parent} is not a directory"
    if op["kind"] == "link":
        if is_link(dst):
            t = link_target(dst) or ""
            return ("OK", "already linked") if same_target(t, str(op["src"])) else ("CONFLICT", f"is a symlink to {t}")
        if dst.exists():
            return "CONFLICT", "exists as a regular " + ("directory" if dst.is_dir() else "file")
        return "NEW", ""
    if is_link(dst):
        return "CONFLICT", "is a symlink"
    if dst.exists():
        return ("OK", "already present") if dst.is_file() and dst.read_bytes() == op["content"] else ("CONFLICT", "exists with different content")
    return "NEW", ""


def backup_path(dst: Path) -> Path:
    return dst.with_name(f"{dst.name}.harness-backup-{date.today():%Y%m%d}")


def conflict_diff(op: dict) -> list[str]:
    dst: Path = op["dst"]
    try:
        if op["kind"] == "link" and op["src"].is_file() and dst.is_file() and not is_link(dst):
            a, b = dst.read_text(encoding="utf-8").splitlines(), op["src"].read_text(encoding="utf-8").splitlines()
        elif op["kind"] == "file" and dst.is_file():
            a, b = dst.read_text(encoding="utf-8").splitlines(), op["content"].decode("utf-8").splitlines()
        else:
            return []
    except (UnicodeDecodeError, OSError):
        return ["(binary or unreadable; diff omitted)"]
    return list(difflib.unified_diff(a, b, "existing", "harness", lineterm="", n=1))[:24]


def report(ops: list[dict], out) -> int:
    conflicts = 0
    for op in ops:
        st, why = classify(op)
        op["status"] = st
        what = f"-> {op['src']}" if op["kind"] == "link" else f"(file, {len(op['content'])} bytes)"
        print(f"  [{st:8}] {op['kind']:4} {op['dst']} {what}" + (f"  ({why})" if why else ""), file=out)
        if st == "CONFLICT":
            conflicts += 1
            print(f"             backup would be: {backup_path(op['dst'])}  (move it yourself, then re-run)", file=out)
            for line in conflict_diff(op):
                print("             " + line, file=out)
    return conflicts


def stale_links(ops: list, state_path: Path, dist: Path) -> list:
    """Links recorded by an earlier install that this version no longer provides (renamed or removed Skills/agents).
    Only links whose recorded source is inside a bundle used by THIS plan are considered, so installing
    one tool never prunes the other tool's links."""
    state = load_state(state_path)
    planned = {op["dst"] for op in ops}
    roots = set()
    for op in ops:
        if op["kind"] == "link":
            try:
                roots.add(op["src"].relative_to(dist).parts[0])
            except (ValueError, IndexError):
                pass
    prefixes = [str(dist / r) + os.sep for r in roots]
    found = []
    for e in state["links"]:
        d = Path(e["dst"])
        if d in planned or not any(e["src"].startswith(x) for x in prefixes):
            continue
        if is_link(d) and same_target(link_target(d) or "", e["src"]):
            found.append({"dst": d, "src": e["src"], "action": "PRUNE"})
        elif is_link(d) or d.exists():
            found.append({"dst": d, "src": e["src"], "action": "FORGET"})  # the user replaced it: leave it alone
        else:
            found.append({"dst": d, "src": e["src"], "action": "FORGET"})
    return found


# ---------- state ----------
def load_state(path: Path) -> dict:
    if path.is_file():
        return json.loads(path.read_text(encoding="utf-8"))
    return {"links": [], "files": [], "dirs": []}


def save_state(path: Path, state: dict) -> None:
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)


def apply(ops: list[dict], state_path: Path, stale: list = ()) -> None:
    state = load_state(state_path)  # saved after every operation so a mid-run failure never orphans links
    for e in stale:
        if e["action"] == "PRUNE":
            remove_link(e["dst"])
        state["links"] = [x for x in state["links"] if x["dst"] != str(e["dst"])]
        save_state(state_path, state)
    for op in ops:
        if op["status"] != "NEW":
            continue
        dst: Path = op["dst"]
        missing = [p for p in reversed(dst.parents) if not p.exists()]
        dst.parent.mkdir(parents=True, exist_ok=True)
        state["dirs"] += [str(p) for p in missing if str(p) not in state["dirs"]]
        save_state(state_path, state)
        if op["kind"] == "link":
            make_link(dst, op["src"])
            state["links"].append({"dst": str(dst), "src": str(op["src"])})
        else:
            with dst.open("xb") as f:
                f.write(op["content"])
            state["files"].append({"dst": str(dst), "sha": sha(op["content"])})
        save_state(state_path, state)


def uninstall(state_path: Path, do_apply: bool, out) -> int:
    state = load_state(state_path)
    keep = {"links": [], "files": [], "dirs": []}
    for e in state["links"]:
        d = Path(e["dst"])
        if is_link(d) and same_target(link_target(d) or "", e["src"]):
            print(f"  [REMOVE ] link {d}", file=out)
            if do_apply:
                remove_link(d)
        else:
            print(f"  [SKIP   ] {d} is no longer the link this tool created; left untouched", file=out)
    for e in state["files"]:
        d = Path(e["dst"])
        if d.is_file() and not is_link(d) and sha(d.read_bytes()) == e["sha"]:
            print(f"  [REMOVE ] file {d}", file=out)
            if do_apply:
                d.unlink()
        else:
            print(f"  [SKIP   ] {d} changed or missing; left untouched", file=out)
    for d in sorted(state["dirs"], key=len, reverse=True):
        p = Path(d)
        if p.is_dir() and not is_link(p) and (not any(p.iterdir()) or not do_apply):
            print(f"  [RMDIR  ] {p} (only if empty after the links above are removed)", file=out)
            if do_apply:
                p.rmdir()
    if do_apply:
        state_path.unlink(missing_ok=True)
    return 0


# ---------- product side ----------
PRODUCT_AGENTS = """# {name} — 製品固有の指示

ハーネスの共通規範（親ディレクトリのAGENTS.md、共通Skills、role）はここへ複製しない。ここには**この製品だけの**情報を書く。

## 製品
- 目的・利用者:
- 技術スタックとコマンド（build / test / lint）:
- 触ってはいけない領域・本番や外部サービスとの境界:

## 記録
- 知見・判断・構成・改善履歴・計測は `docs/engineering/`（初期記録は `install.py init-product` が生成）。
"""


def product_files(name: str, dist: Path) -> dict[str, bytes]:
    base = dist / "codex-project"
    files = {f"docs/engineering/{n}.md": (base / f"docs/engineering/{n}.md").read_bytes()
             for n in ("architecture", "lessons-learned", "decision-log")}
    out = {"AGENTS.md": PRODUCT_AGENTS.format(name=name).encode()}
    pat = re.compile(r"(?<!!)\[([^\]\n]*)\]\(([^)\n#]+)(#[^)\n]*)?\)")
    mine = {"architecture", "lessons-learned", "decision-log"}
    for n in sorted(mine):
        t = files[f"docs/engineering/{n}.md"].decode("utf-8")
        # harness-owned docs are not copied into the product repo: keep the name, drop any link to a file we do not produce
        t = pat.sub(lambda m: m.group(0) if re.match(r"[a-zA-Z][a-zA-Z0-9+.-]*:", m.group(2)) or
                    (m.group(2).endswith(".md") and m.group(2)[:-3] in mine) else m.group(1), t)
        out[f"docs/engineering/{n}.md"] = t.encode()
    out["docs/engineering/improvement-backlog.md"] = (
        "# 改善バックログ（この製品の記録）\n\n改善候補・承認・効果確認の履歴だけをここに残す。手順はハーネス共通文書の improvement-backlog を参照する。\n\n"
        f"{HISTORY_HEADING}\n\n{HISTORY_STUB}").encode()
    out["docs/engineering/metrics/.gitkeep"] = b""
    return out


def init_product(target: Path, do_apply: bool, out, dist: Path | None = None) -> int:
    target = Path(os.path.abspath(target.expanduser()))
    if not NAME.match(target.name):
        raise InstallError("product directory name is unsafe")
    if not target.is_dir():
        raise InstallError("product directory must already exist (this tool does not create products)")
    ops = [{"kind": "file", "dst": target / rel, "content": body} for rel, body in product_files(target.name, (dist or default_dist()).resolve()).items()]
    conflicts = report(ops, out)
    if conflicts:
        print(f"ABORT: {conflicts} existing file(s) would be overwritten; nothing was changed.", file=out)
        return 2
    if do_apply:
        for op in ops:
            if op["status"] == "NEW":
                op["dst"].parent.mkdir(parents=True, exist_ok=True)
                with op["dst"].open("xb") as f:
                    f.write(op["content"])
        print("Initial records created. Edit AGENTS.md for this product.", file=out)
    else:
        print("DRY-RUN: nothing changed. Re-run with --apply.", file=out)
    return 0


def doctor(products: Path, out, dist: Path | None = None) -> int:
    """Product AGENTS.md must hold product-specific text only: no line of the harness core may be repeated."""
    base = (dist or default_dist()).resolve()
    cores = [base / "codex-global/AGENTS.md", base / "claude-global/AGENTS.md"]
    if not all(c.is_file() for c in cores):
        raise InstallError("bundles are missing" + ("; run export.py first" if DEV else "; re-extract the Zip"))
    core_lines = {l.strip() for c in cores for l in c.read_text(encoding="utf-8").splitlines() if len(l.strip()) >= 20}
    bad = 0
    for d in sorted(p for p in products.iterdir() if p.is_dir() and not p.name.startswith(".")) if products.is_dir() else []:
        for name in ("AGENTS.md", "CLAUDE.md"):
            f = d / name
            if f.is_file():
                dup = [l for l in f.read_text(encoding="utf-8").splitlines() if l.strip() in core_lines]
                skills = [p for p in (d / ".claude/skills", d / ".agents/skills") if p.exists()]
                if dup or skills:
                    bad += 1
                    print(f"  [DUPLICATE] {f}: {len(dup)} core line(s) repeated" + (f"; also has {[str(s) for s in skills]}" if skills else ""), file=out)
    print("doctor: " + ("OK, no double-loaded rules found" if not bad else f"{bad} problem(s)"), file=out)
    return 1 if bad else 0


def verify_release(dist: Path) -> None:
    """Zip distribution: every shipped file must match SHA256SUMS (detects a damaged or edited download)."""
    sums = dist.parent / "SHA256SUMS"
    if not sums.is_file():
        raise InstallError("SHA256SUMS is missing next to bundles/; re-extract the Zip")
    listed = {}
    for line in sums.read_text(encoding="utf-8").splitlines():
        digest, _, rel = line.partition("  ")
        listed[rel] = digest
    for rel, digest in listed.items():
        f = dist.parent / rel
        if not f.is_file() or sha(f.read_bytes()) != digest:
            raise InstallError(f"checksum mismatch or missing file: {rel} (re-extract the Zip)")
    extra = {p.relative_to(dist.parent).as_posix() for p in dist.rglob("*") if p.is_file() or p.is_symlink()} - set(listed)
    if extra:
        raise InstallError(f"files not listed in SHA256SUMS: {sorted(extra)[:3]}")


# ---------- project form: install into / update a single repository ----------
PROJECT_RECORD = ".harness-project.json"
NOT_SHIPPED = {"README.md", "CHANGELOG.md", "DISTRIBUTION_TERMS.md", MARKER}  # harness-level files, never copied into a product repo
RECORD_FILES = {f"docs/engineering/{n}.md" for n in ("architecture", "lessons-learned", "decision-log", "improvement-backlog")}


def project_files(bundle: Path) -> dict:
    out = {}
    for f in sorted(bundle.rglob("*")):
        if f.is_file() and not f.is_symlink():
            rel = f.relative_to(bundle).as_posix()
            if rel in NOT_SHIPPED or rel.endswith("/.DS_Store") or "__pycache__" in rel:
                continue
            out[rel] = f.read_bytes()
    return out


def project_sync(target: Path, tool: str, dist: Path, do_apply: bool, out) -> int:
    """Install or update the self-contained project form without ever losing your own work.

    - your records (architecture / lessons-learned / decision-log / improvement-backlog, metrics/) are created
      when missing and never changed afterwards;
    - a harness file is replaced only if it is still exactly what this tool installed (checked by hash);
      a file you edited, or that already existed before, is kept and reported;
    - a file the new version no longer ships is removed only if you never edited it."""
    target = Path(os.path.abspath(target.expanduser()))
    name = {"claude": "claude-project", "codex": "codex-project"}[tool]
    bundle = dist / name
    if not (bundle / "AGENTS.md").is_file():
        raise InstallError(f"{bundle} is missing" + ("; run export.py first" if DEV else "; re-extract the Zip"))
    if not target.is_dir():
        raise InstallError(f"{target} is not a directory")
    home = Path.home().resolve()
    if target.resolve() in (home, Path(home.anchor)) or dist.resolve() == target.resolve() or dist.resolve() in target.resolve().parents:
        raise InstallError("choose the product repository itself, not the home directory or the harness folder")
    if is_link(target):
        raise InstallError("target is a symlink; use the real path")
    new = project_files(bundle)
    rec_path = target / PROJECT_RECORD
    rec = json.loads(rec_path.read_text(encoding="utf-8")) if rec_path.is_file() else {"tool": tool, "files": {}}
    if rec["files"] and rec.get("tool") != tool:
        raise InstallError(f"this repository was installed with the {rec.get('tool')} project form; remove it first or use that tool")
    old = rec["files"]
    plan = []
    for rel, data in new.items():
        dst = target / rel
        for parent in [dst.parent, *dst.parent.parents]:
            if parent == target or target not in parent.parents:
                break
            if is_link(parent) or (parent.exists() and not parent.is_dir()):
                raise InstallError(f"{parent} is a symlink or not a directory; nothing was changed")
        is_record = rel in RECORD_FILES or rel.startswith("docs/engineering/metrics/")
        if is_link(dst):
            plan.append(("KEEP", rel, "is a symlink"))
        elif not dst.exists():
            plan.append(("ADD", rel, "your record (created once, never changed again)" if is_record else ""))
        else:
            cur = sha(dst.read_bytes())
            if cur == sha(data):
                plan.append(("SAME", rel, "") if is_record or old.get(rel) == cur else ("ADOPT", rel, "already identical; now tracked"))
            elif is_record:
                plan.append(("KEEP", rel, "your record; never overwritten"))
            elif rel in old and old[rel] == cur:
                plan.append(("UPDATE", rel, "unchanged since installed; replaced by the new version"))
            else:
                plan.append(("KEEP", rel, "differs and is yours (edited or pre-existing); merge by hand, see diff"))
    for rel, digest in sorted(old.items()):
        if rel in new:
            continue
        dst = target / rel
        if not dst.is_file() or is_link(dst):
            plan.append(("FORGET", rel, "already gone"))
        elif sha(dst.read_bytes()) == digest:
            plan.append(("REMOVE", rel, "no longer shipped, never edited"))
        else:
            plan.append(("KEEP", rel, "no longer shipped but you edited it; left in place"))
    print(f"{'APPLY' if do_apply else 'DRY-RUN'}: project form ({name}) -> {target}", file=out)
    counts = {}
    for st, rel, why in plan:
        counts[st] = counts.get(st, 0) + 1
        if st != "SAME":
            print(f"  [{st:7}] {rel}" + (f"  ({why})" if why else ""), file=out)
            if st == "KEEP" and rel in new and (target / rel).is_file() and not why.startswith("is a symlink"):
                try:
                    a = (target / rel).read_text(encoding="utf-8").splitlines()
                    for line in list(difflib.unified_diff(a, new[rel].decode("utf-8").splitlines(), "yours", "harness", lineterm="", n=0))[:8]:
                        print("             " + line, file=out)
                except (UnicodeDecodeError, OSError):
                    print("             (binary or unreadable; diff omitted)", file=out)
    print("summary: " + ", ".join(f"{k}={v}" for k, v in sorted(counts.items())), file=out)
    print("Do not combine the project form with the global install in the same repository (rules would be loaded twice).", file=out)
    if not do_apply:
        print("\nDRY-RUN: nothing changed. Re-run with --apply.", file=out)
        return 0
    files = dict(old)
    for st, rel, why in plan:
        dst = target / rel
        if st in ("ADD", "UPDATE"):
            dst.parent.mkdir(parents=True, exist_ok=True)
            tmp = dst.with_name(dst.name + ".harness-tmp")
            tmp.write_bytes(new[rel])
            tmp.replace(dst)
            if not (rel in RECORD_FILES or rel.startswith("docs/engineering/metrics/")):
                files[rel] = sha(new[rel])
        elif st == "ADOPT":
            files[rel] = sha(new[rel])
        elif st in ("REMOVE", "FORGET"):
            if st == "REMOVE":
                dst.unlink()
            files.pop(rel, None)
    save_state(rec_path, {"tool": tool, "files": files})
    print(f"\nApplied. Install record: {rec_path} (keep it; it is how the next update knows which files are still untouched).", file=out)
    return 0


# ---------- cli ----------
def run_install(a, out) -> int:
    home = a.home.resolve() if a.home else Path.home().resolve()
    products = Path(os.path.abspath(a.products_dir.expanduser())) if a.products_dir else home / "Products"
    for var in ("CODEX_HOME", "CLAUDE_CONFIG_DIR"):
        if os.environ.get(var):
            print(f"WARNING: ${var} is set; tools may read their config from there instead of the home paths used below.", file=out)
    dist = (a.dist or default_dist()).resolve()
    if DEV:
        res = va.validate(REPO / "src", dist)
        if res["errors"]:
            raise InstallError("dist is stale or invalid; regenerate: " + "; ".join(res["errors"][:2]))
    else:
        verify_release(dist)
    state = a.state or products / STATE_NAME
    ops = build_plan(a.tool, dist, products, home, a.codex_mode)
    print(f"{'APPLY' if a.apply else 'DRY-RUN'}: tool={a.tool} products={products} home={home} codex-mode={a.codex_mode}", file=out)
    conflicts = report(ops, out)
    stale = stale_links(ops, state, dist)
    for e in stale:
        if e["action"] == "PRUNE":
            print(f"  [PRUNE   ] link {e['dst']} (no longer provided by this version; removed with --apply)", file=out)
        else:
            print(f"  [FORGET  ] {e['dst']} was changed or removed by you; left untouched, dropped from the install record", file=out)
    if a.tool in ("codex", "both"):
        print("\nCodex: " + CODEX_NOTE[a.codex_mode], file=out)
    print("\nNot applied (merge by hand): ~/.claude/settings.json env (see settings.fragment.json), ~/.codex/config.toml (see config.fragment.toml).", file=out)
    if conflicts:
        print(f"\nABORT: {conflicts} conflict(s). Nothing was changed, even with --apply.", file=out)
        return 2
    if not a.apply:
        print("\nDRY-RUN: nothing changed. Re-run with --apply.", file=out)
        return 0
    apply(ops, state, stale)
    print(f"\nApplied. State recorded in {state} (needed for uninstall). Start a NEW session to load the rules.", file=out)
    return 0


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--self-test", action="store_true")
    sub = p.add_subparsers(dest="cmd")
    for name in ("install", "uninstall"):
        s = sub.add_parser(name)
        s.add_argument("--apply", action="store_true", help="actually change files (default: dry-run)")
        s.add_argument("--state", type=Path, default=None, help="default: <products-dir>/" + STATE_NAME)
        if name == "uninstall":
            s.add_argument("--products-dir", type=Path, default=Path("~/Products"))
        if name == "install":
            s.add_argument("--tool", choices=("claude", "codex", "both"), default="both")
            s.add_argument("--products-dir", type=Path, default=None, help="default: <home>/Products")
            s.add_argument("--codex-mode", choices=("A", "B", "C"), default="C")
            s.add_argument("--dist", type=Path, default=None, help="default: bundles/ next to this script, or <repo>/dist")
            s.add_argument("--home", type=Path, help="override the home directory (testing only; the default products dir follows it)")
    s = sub.add_parser("init-product"); s.add_argument("dir", type=Path); s.add_argument("--apply", action="store_true"); s.add_argument("--dist", type=Path, default=None)
    s = sub.add_parser("project", help="install or update the self-contained project form in ONE repository (keeps your records and edits)")
    s.add_argument("dir", type=Path); s.add_argument("--tool", choices=("claude", "codex"), required=True)
    s.add_argument("--apply", action="store_true"); s.add_argument("--dist", type=Path, default=None)
    s = sub.add_parser("doctor"); s.add_argument("--products-dir", type=Path, default=Path("~/Products")); s.add_argument("--dist", type=Path, default=None)
    return p


def self_test() -> None:
    import io
    if not DEV:
        raise SystemExit("self-test runs in the development repository only")
    assert (MARKER, HISTORY_HEADING, HISTORY_STUB) == (ex.MARKER, ex.HISTORY_HEADING, ex.HISTORY_STUB)
    if not __debug__:
        raise SystemExit("self-test relies on assert; do not run with python -O")
    with tempfile.TemporaryDirectory(prefix="harness-install-") as td:
        base = Path(td).resolve()
        dist = REPO / "dist"
        for t in ex.TARGETS:  # use the real generated bundles (regenerated if absent)
            if not (dist / t / ex.MARKER).is_file():
                ex.export_bundle(REPO / "src", dist / t, t)
        home, products, state = base / "home", base / "Products", base / "state.json"
        home.mkdir(); products.mkdir()
        P = parser()

        def run(*argv):
            buf = io.StringIO()
            args = P.parse_args(list(argv))
            if args.cmd == "install":
                rc = run_install(args, buf)
            elif args.cmd == "uninstall":
                rc = uninstall(args.state, args.apply, buf)
            elif args.cmd == "init-product":
                rc = init_product(args.dir, args.apply, buf)
            else:
                rc = doctor(args.products_dir, buf)
            return rc, buf.getvalue()
        common = ["--products-dir", str(products), "--home", str(home), "--state", str(state)]
        # dry-run changes nothing and shows destinations
        rc, text = run("install", *common)
        assert rc == 0 and "DRY-RUN" in text and "[NEW" in text and not any(home.iterdir()) and not any(products.iterdir())
        assert "codex-mode=C" in text and "全体適用" in text
        # apply creates links only
        rc, _ = run("install", "--apply", *common)
        assert rc == 0 and (home / ".claude/skills/code-review").is_symlink() and (products / "AGENTS.md").is_symlink()
        assert (home / ".codex/AGENTS.md").is_symlink() and (home / ".agents/skills/_shared").is_symlink()
        assert (products / "CLAUDE.md").read_text().strip().endswith("@AGENTS.md")
        # an update drops links to Skills this version no longer provides, but only the ones this tool made,
        # and never the other tool's links
        cl_bundle = Path(link_target(home / ".claude/skills/code-review")).parent.parent
        cx_bundle = cl_bundle.parent / "codex-global"
        gone, mine, other = home / ".claude/skills/gone-skill", home / ".claude/skills/user-skill", home / ".codex/agents/x.toml"
        st = load_state(state)
        for dst, src in ((gone, cl_bundle / "skills/gone-skill"), (mine, cl_bundle / "skills/user-skill"), (other, cx_bundle / "agents/x.toml")):
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.symlink_to(src if dst is not mine else base)
            st["links"].append({"dst": str(dst), "src": str(src)})
        save_state(state, st)
        rc, text = run("install", "--tool", "claude", *common)
        assert rc == 0 and "[PRUNE" in text and "gone-skill" in text and "[FORGET" in text and "x.toml" not in text and is_link(gone)
        rc, text = run("install", "--tool", "claude", "--apply", *common)
        recorded = {e["dst"] for e in load_state(state)["links"]}
        assert rc == 0 and not is_link(gone) and is_link(mine) and is_link(other)
        assert str(gone) not in recorded and str(mine) not in recorded and str(other) in recorded
        mine.unlink(); other.unlink()
        save_state(state, {**load_state(state), "links": [e for e in load_state(state)["links"] if e["dst"] != str(other)]})
        # idempotent
        rc, text = run("install", "--apply", *common)
        assert rc == 0 and "[NEW" not in text
        # uninstall dry-run changes nothing; apply removes only our links, keeps foreign files
        (home / ".claude/skills/my-own-skill").mkdir()
        rc, _ = run("uninstall", "--state", str(state))
        assert (home / ".claude/skills/code-review").is_symlink()
        run("uninstall", "--apply", "--state", str(state))
        assert not (home / ".claude/skills/code-review").exists() and (home / ".claude/skills/my-own-skill").is_dir()
        assert not state.exists() and not (products / "AGENTS.md").exists()
        # a conflicting existing file aborts the whole run, with backup path and diff, and nothing is changed
        (home / ".codex").mkdir(exist_ok=True); (home / ".codex/AGENTS.md").write_text("my own rules\n")
        rc, text = run("install", "--apply", *common)
        assert rc == 2 and "CONFLICT" in text and "harness-backup-" in text and "my own rules" in text
        assert (home / ".codex/AGENTS.md").read_text() == "my own rules\n"
        assert not (home / ".claude/skills/code-review").exists() and not state.exists()
        # an existing foreign symlink is also a conflict
        (home / ".codex/AGENTS.md").unlink(); (home / ".codex/AGENTS.md").symlink_to(base)
        assert run("install", "--apply", *common)[0] == 2
        (home / ".codex/AGENTS.md").unlink()
        # uninstall leaves a link the user has since re-pointed
        run("install", "--apply", *common)
        l = home / ".claude/skills/bug-fix"; l.unlink(); l.symlink_to(base)
        rc, text = run("uninstall", "--apply", "--state", str(state))
        assert l.is_symlink() and "SKIP" in text
        l.unlink()
        # codex mode A writes envrc under Products only; B writes a marker; neither touches config.toml/auth
        s2 = base / "state2.json"
        h2, p2 = base / "h2", base / "P2"; h2.mkdir(); p2.mkdir()
        a2 = ["--products-dir", str(p2), "--home", str(h2), "--state", str(s2), "--tool", "codex"]
        if IS_WIN:
            assert run("install", "--apply", "--codex-mode", "A", *a2)[0] == 0
            ps = (p2 / "codex-here.ps1").read_bytes()
            assert ps.startswith(b"\xef\xbb\xbf") and b"$env:CODEX_HOME = '" in ps and b"& codex @args" in ps
            assert not (p2 / ".envrc").exists() and not (h2 / ".codex").exists()
            run("uninstall", "--apply", "--state", str(s2))
            assert not (p2 / "codex-here.ps1").exists()
        else:
            assert run("install", "--apply", "--codex-mode", "A", *a2)[0] == 0
            assert f"export CODEX_HOME={p2 / '.codex-home'}\n" == (p2 / ".envrc").read_text() and not (h2 / ".codex/AGENTS.md").exists()
            assert not (p2 / ".codex-home/auth.json").exists() and not (h2 / ".codex/config.toml").exists()
            assert not (h2 / ".codex").exists(), "mode A must not touch the real ~/.codex at all"
            assert (p2 / ".codex-home/tools/ai_harness").is_symlink()
            run("uninstall", "--apply", "--state", str(s2))
        assert run("install", "--apply", "--codex-mode", "B", *a2)[0] == 0 and (p2 / ".harness-root").is_file()
        run("uninstall", "--apply", "--state", str(s2))
        # a dangling or symlinked parent directory is a conflict (nothing written, nothing orphaned)
        h3, s3 = base / "h3", base / "state3.json"; h3.mkdir(); (h3 / ".claude").mkdir()
        (h3 / ".claude/skills").symlink_to(base / "nowhere")
        a3 = ["--products-dir", str(base / "P3"), "--home", str(h3), "--state", str(s3), "--tool", "claude"]
        rc, text = run("install", "--apply", *a3)
        assert rc == 2 and "is a symlink" in text and not (base / "P3").exists() and not s3.exists()
        (h3 / ".claude/skills").unlink(); (base / "elsewhere").mkdir(); (h3 / ".claude/skills").symlink_to(base / "elsewhere")
        assert run("install", "--apply", *a3)[0] == 2 and not any((base / "elsewhere").iterdir())
        # --home alone scopes the products dir too (a test run must never plan into the real ~/Products)
        h4 = base / "h4"; h4.mkdir()
        rc, text = run("install", "--home", str(h4), "--state", str(base / "s4.json"), "--tool", "claude")
        assert f"products={h4 / 'Products'}" in text and "/Users/" not in text.replace(str(REPO), "")
        # an .envrc path that could inject shell is refused
        weird = base / "P $(x)"; weird.mkdir()
        if not IS_WIN:  # on Windows the launcher is a PowerShell single-quoted string, not a shell line
            try:
                run("install", "--apply", "--codex-mode", "A", "--products-dir", str(weird), "--home", str(h4), "--state", str(base / "s5.json"), "--tool", "codex")
            except InstallError:
                pass
            else:
                raise AssertionError("unsafe envrc path accepted")
            assert not (weird / ".envrc").exists()
        # project form: install, then update without losing records or edits
        import io, shutil as _sh
        real = cl_bundle.parent / "claude-project"
        d1, repo = base / "d1", base / "repoP"
        _sh.copytree(real, d1 / "claude-project"); repo.mkdir()
        (repo / "README.md").write_text("my product\n", encoding="utf-8")
        buf = io.StringIO(); assert project_sync(repo, "claude", d1, False, buf) == 0 and not (repo / "AGENTS.md").exists()
        assert not (repo / PROJECT_RECORD).exists()
        buf = io.StringIO(); assert project_sync(repo, "claude", d1, True, buf) == 0
        assert (repo / "AGENTS.md").is_file() and (repo / PROJECT_RECORD).is_file() and (repo / "README.md").read_text(encoding="utf-8") == "my product\n"
        skill_rel = next(r for r in project_files(real) if r.endswith("SKILL.md"))
        doc_rel = "docs/engineering/execution-flow.md"
        (repo / "docs/engineering/lessons-learned.md").write_text("MY LESSONS\n", encoding="utf-8")
        (repo / skill_rel).write_text("my edited skill\n", encoding="utf-8")
        # version 2: a doc changes, the edited skill changes, a record template changes, a file is removed, one is added
        d2 = base / "d2"; _sh.copytree(d1, d2)
        b2 = d2 / "claude-project"
        (b2 / doc_rel).write_text("NEW DOC V2\n", encoding="utf-8")
        (b2 / skill_rel).write_text("harness skill v2\n", encoding="utf-8")
        (b2 / "docs/engineering/lessons-learned.md").write_text("TEMPLATE V2\n", encoding="utf-8")
        (b2 / "docs/engineering/sources.md").unlink()
        (b2 / "docs/engineering/brand-new.md").write_text("added in v2\n", encoding="utf-8")
        buf = io.StringIO(); assert project_sync(repo, "claude", d2, False, buf) == 0
        t = buf.getvalue()
        assert "[UPDATE ] " + doc_rel in t and "[KEEP   ] " + skill_rel in t and "[ADD    ] docs/engineering/brand-new.md" in t
        assert "[REMOVE ] docs/engineering/sources.md" in t and "lessons-learned.md" in t and "[KEEP   ] docs/engineering/lessons-learned.md" in t
        assert (repo / "docs/engineering/sources.md").exists() and "DRY-RUN" in t
        buf = io.StringIO(); assert project_sync(repo, "claude", d2, True, buf) == 0
        assert (repo / doc_rel).read_text(encoding="utf-8") == "NEW DOC V2\n"
        assert (repo / skill_rel).read_text(encoding="utf-8") == "my edited skill\n"
        assert (repo / "docs/engineering/lessons-learned.md").read_text(encoding="utf-8") == "MY LESSONS\n"
        assert not (repo / "docs/engineering/sources.md").exists() and (repo / "docs/engineering/brand-new.md").is_file()
        buf = io.StringIO(); assert project_sync(repo, "claude", d2, False, buf) == 0 and "[UPDATE" not in buf.getvalue() and "[ADD" not in buf.getvalue()
        for bad in (Path.home(), d2):
            try:
                project_sync(bad, "claude", d2, False, io.StringIO())
            except InstallError:
                pass
            else:
                raise AssertionError("project form accepted a forbidden target")
        try:
            project_sync(repo, "codex", d2, False, io.StringIO())
        except InstallError:
            pass
        else:
            raise AssertionError("tool switch must be refused")
        # product init: dry-run default, never overwrites, no harness text copied, doctor passes
        prod = products / "shop"; prod.mkdir()
        rc, text = run("init-product", str(prod))
        assert rc == 0 and "DRY-RUN" in text and not (prod / "AGENTS.md").exists()
        assert run("init-product", "--apply", str(prod))[0] == 0 and (prod / "docs/engineering/lessons-learned.md").is_file()
        (prod / "AGENTS.md").write_text("mine\n")
        assert run("init-product", "--apply", str(prod))[0] == 2 and (prod / "AGENTS.md").read_text() == "mine\n"
        (prod / "AGENTS.md").write_text(PRODUCT_AGENTS.format(name="shop"))
        for f in (prod / "docs/engineering").glob("*.md"):
            assert not re.search(r"\]\((?!https?:)[^)]*(agent-workflow|testing-strategy|development-principles)", f.read_text()), "link to harness-owned doc survived"
        pat = re.compile(r"\]\((?!https?:)([^)]+\.md)")
        for f in (prod / "docs/engineering").glob("*.md"):
            for tgt in pat.findall(f.read_text()):
                assert (f.parent / tgt).exists(), f"{f.name} links to harness-owned {tgt}"
        import contextlib
        real_repo_dist = REPO / "dist"
        assert run("doctor", "--products-dir", str(products))[0] == 0
        core_line = next(l for l in (real_repo_dist / "codex-global/AGENTS.md").read_text().splitlines() if len(l.strip()) >= 20)
        (prod / "AGENTS.md").write_text(PRODUCT_AGENTS.format(name="shop") + core_line + "\n")
        rc, text = run("doctor", "--products-dir", str(products))
        assert rc == 1 and "DUPLICATE" in text
    print("PASS install self-test: dry-run default, conflict abort with backup+diff, idempotence, uninstall removes only own links, modes A/B/C, init-product no-overwrite, doctor duplicate detection")


def main() -> int:
    for stream in (sys.stdout, sys.stderr):  # a legacy console code page must not crash on non-ASCII text
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="replace")
    a = parser().parse_args()
    try:
        if a.self_test:
            self_test()
            return 0
        if a.cmd == "install":
            return run_install(a, sys.stdout)
        if a.cmd == "uninstall":
            return uninstall(a.state or Path(os.path.abspath(a.products_dir.expanduser())) / STATE_NAME, a.apply, sys.stdout)
        if a.cmd == "init-product":
            return init_product(a.dir, a.apply, sys.stdout, a.dist)
        if a.cmd == "project":
            d = (a.dist or default_dist()).resolve()
            if DEV:
                res = va.validate(REPO / "src", d)
                if res["errors"]:
                    raise InstallError("dist is stale or invalid; regenerate: " + "; ".join(res["errors"][:2]))
            else:
                verify_release(d)
            return project_sync(a.dir, a.tool, d, a.apply, sys.stdout)
        if a.cmd == "doctor":
            return doctor(Path(os.path.abspath(a.products_dir.expanduser())), sys.stdout, a.dist)
        parser().error("a command or --self-test is required")
    except (InstallError, *EXPORT_ERRORS, OSError, ValueError) as e:
        print(f"Refused: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
