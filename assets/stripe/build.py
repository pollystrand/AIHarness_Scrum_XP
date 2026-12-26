#!/usr/bin/env python3
"""Render the Stripe product image (1200x1200) and the hero image (1600x900) as PNG with headless Chrome.

    python3 assets/stripe/build.py            # uses NAME / TAGLINE below
Change NAME and TAGLINE here only; no logos of third parties are used.
"""
import subprocess, tempfile
from pathlib import Path

NAME = "Belay"                      # provisional product name
TAGLINE = "Scrum × XP for AI coding agents"
SUB_JA = "スクラムとXPの習慣を、AIコーディングエージェントの日常運用に"
CHIPS = ["Claude Code", "Codex", "Lite · Standard · Full"]
POINTS = ["独立したレビューを標準で", "作業の大きさに合わせて自動で軽重を選択", "記録から規則を育てる（承認は人間）"]
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
OUT = Path(__file__).resolve().parent

EMBLEM = """
<svg viewBox="0 0 400 400" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#5eead4"/><stop offset="1" stop-color="#38bdf8"/></linearGradient>
  </defs>
  <g transform="rotate(-24 200 200)">
    <rect x="95" y="40" width="210" height="320" rx="105" fill="none" stroke="url(#g)" stroke-width="26" stroke-linecap="round"
          stroke-dasharray="860 90" stroke-dashoffset="-40"/>
    <line x1="305" y1="145" x2="305" y2="205" stroke="#e2e8f0" stroke-width="12" stroke-linecap="round" opacity=".0"/>
  </g>
  <g fill="none" stroke="#f8fafc" stroke-width="14" stroke-linecap="round" stroke-linejoin="round">
    <path d="M150 168 A62 62 0 0 1 252 150"/><path d="M252 150 l-4 -24 m4 24 l-24 3"/>
    <path d="M250 232 A62 62 0 0 1 148 250"/><path d="M148 250 l4 24 m-4 -24 l24 -3"/>
  </g>
  <path d="M178 202 l16 16 l30 -34" fill="none" stroke="#5eead4" stroke-width="16" stroke-linecap="round" stroke-linejoin="round"/>
</svg>"""

FONT = '"Hiragino Sans","Hiragino Kaku Gothic ProN","Yu Gothic","Helvetica Neue",Arial,sans-serif'
BASE = f"""
*{{box-sizing:border-box;margin:0;padding:0}}
html,body{{width:100%;height:100%;overflow:hidden}}
body{{font-family:{FONT};color:#f8fafc;background:radial-gradient(1100px 900px at 15% 10%,#16345c 0%,#0b1b33 55%,#07101f 100%)}}
.chip{{display:inline-block;border:2px solid rgba(148,163,184,.55);color:#cbd5e1;border-radius:999px;padding:.35em 1em;margin:0 .6em .6em 0;font-size:inherit}}
"""

PRODUCT = f"""<!doctype html><meta charset=utf-8><style>{BASE}
body{{display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center}}
.emb{{width:560px;height:560px;margin-top:-20px}}
h1{{font-size:150px;letter-spacing:.02em;line-height:1;margin-top:10px}}
.tag{{font-size:44px;color:#7dd3fc;margin-top:26px}}
.sub{{font-size:30px;color:#cbd5e1;margin-top:22px;max-width:960px;line-height:1.5}}
.chips{{font-size:28px;margin-top:40px}}
</style><div class=emb>{EMBLEM}</div><h1>{NAME}</h1><div class=tag>{TAGLINE}</div>
<div class=sub>{SUB_JA}</div><div class=chips>{''.join(f'<span class=chip>{c}</span>' for c in CHIPS)}</div>"""

HERO = f"""<!doctype html><meta charset=utf-8><style>{BASE}
body{{display:flex;align-items:center;padding:0 110px;gap:80px}}
.l{{flex:1}} .emb{{width:520px;height:520px;flex:none}}
h1{{font-size:150px;line-height:1;letter-spacing:.02em}}
.tag{{font-size:44px;color:#7dd3fc;margin-top:22px}}
ul{{list-style:none;margin-top:44px;font-size:34px;line-height:1.5;color:#e2e8f0}}
li::before{{content:"";display:inline-block;width:14px;height:14px;border-radius:50%;background:#5eead4;margin-right:18px;vertical-align:middle}}
.chips{{font-size:26px;margin-top:40px}}
</style><div class=l><h1>{NAME}</h1><div class=tag>{TAGLINE}</div>
<ul>{''.join(f'<li>{p}</li>' for p in POINTS)}</ul><div class=chips>{''.join(f'<span class=chip>{c}</span>' for c in CHIPS)}</div></div>
<div class=emb>{EMBLEM}</div>"""


def render(html: str, name: str, w: int, h: int) -> None:
    with tempfile.TemporaryDirectory() as td:
        f = Path(td) / "p.html"
        f.write_text(html, encoding="utf-8")
        out = OUT / name
        subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", f"--user-data-dir={td}/prof",
                        f"--window-size={w},{h}", "--force-device-scale-factor=1", f"--screenshot={out}", f.as_uri()],
                       check=True, capture_output=True, timeout=120)
    print(out, out.stat().st_size, "bytes")


if __name__ == "__main__":
    render(PRODUCT, "product-1200x1200.png", 1200, 1200)
    render(HERO, "hero-1600x900.png", 1600, 900)
