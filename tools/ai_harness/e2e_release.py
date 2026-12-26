#!/usr/bin/env python3
"""End-to-end check of a release Zip on the current OS (used by CI on Linux / macOS / Windows).

    python3 tools/ai_harness/e2e_release.py path/to/ai-harness-<version>.zip

Extracts the Zip into a temporary folder, then runs the SHIPPED install.py with a temporary home:
dry-run (nothing changes) -> apply -> links resolve -> init-product -> doctor -> tamper is refused -> uninstall.
Standard library only; works on Python 3.8+. Never touches the real home directory.
"""
import os
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path


def run(py_args, cwd, expect=0):
    r = subprocess.run([sys.executable, "-I", *py_args], cwd=str(cwd), capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    print(f"$ install.py {' '.join(py_args[1:])}  -> rc={r.returncode}")
    if (r.returncode != expect) if expect is not None else (r.returncode == 0):
        print(r.stdout[-1500:], r.stderr[-1500:])
        raise SystemExit(f"FAIL: expected rc={expect}, got {r.returncode}")
    return r.stdout + r.stderr


def main() -> int:
    if len(sys.argv) != 2 or not Path(sys.argv[1]).is_file():
        print(__doc__)
        return 2
    with tempfile.TemporaryDirectory() as td:
        base = Path(os.path.realpath(td))
        home = base / "home"
        products = home / "Products"
        products.mkdir(parents=True)
        with zipfile.ZipFile(sys.argv[1]) as z:
            z.extractall(base / "x")
        root = next((base / "x").iterdir())
        harness = products / ".harness"
        root.rename(harness)
        for need in ("GUIDE.pdf", "README.md", "install.py", "SHA256SUMS", "DISTRIBUTION_TERMS.md", "bundles/claude-global/AGENTS.md"):
            assert (harness / need).is_file(), f"missing in release: {need}"
        assert not (harness / "legacy").exists() and not (harness / ".git").exists()
        common = ["--home", str(home)]
        out = run(["install.py", "install", *common], harness)
        assert "DRY-RUN" in out and not (home / ".claude").exists(), "dry-run changed something"
        run(["install.py", "install", *common, "--apply"], harness)
        skill = home / ".claude/skills/code-review"
        assert skill.is_symlink() or (os.path.isdir(skill)), "skill link missing"
        assert (skill / "SKILL.md").is_file(), "skill link does not resolve"
        assert (products / "AGENTS.md").read_text(encoding="utf-8").strip(), "core rules do not resolve"
        assert (home / ".codex/AGENTS.md").read_text(encoding="utf-8").strip()
        shop = products / "shop"
        shop.mkdir()
        run(["install.py", "init-product", str(shop), "--apply"], harness)
        assert (shop / "AGENTS.md").is_file() and (shop / "docs/engineering/lessons-learned.md").is_file()
        out = run(["install.py", "doctor", "--products-dir", str(products)], harness)
        assert "OK" in out
        run(["install.py", "install", *common], harness)  # idempotent re-run: no conflict
        # project form: install, keep my record on re-run
        repo = base / "repo"
        repo.mkdir()
        run(["install.py", "project", str(repo), "--tool", "claude"], harness)
        assert not (repo / "AGENTS.md").exists(), "project dry-run changed something"
        run(["install.py", "project", str(repo), "--tool", "claude", "--apply"], harness)
        mine = repo / "docs/engineering/lessons-learned.md"
        assert (repo / "AGENTS.md").is_file() and mine.is_file() and (repo / ".harness-project.json").is_file()
        mine.write_text("MY LESSONS\n", encoding="utf-8")
        out = run(["install.py", "project", str(repo), "--tool", "claude", "--apply"], harness)
        assert mine.read_text(encoding="utf-8") == "MY LESSONS\n" and "[UPDATE" not in out
        # tamper: a changed bundle file must be refused
        core = harness / "bundles/claude-global/AGENTS.md"
        original = core.read_bytes()
        core.write_bytes(original + b"x\n")
        out = run(["install.py", "install", *common], harness, expect=None)
        assert "checksum" in out.lower()
        core.write_bytes(original)
        run(["install.py", "uninstall", "--products-dir", str(products), "--apply"], harness)
        left = [p for p in home.rglob("*") if p.is_symlink()]
        assert not left, f"links left after uninstall: {left[:3]}"
        assert (shop / "AGENTS.md").is_file(), "uninstall must not delete product files"
    print("E2E PASS on", sys.platform, sys.version.split()[0])
    return 0


if __name__ == "__main__":
    sys.exit(main())
