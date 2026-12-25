#!/usr/bin/env python3
"""Static estimate of files/characters loaded per scenario: before (legacy/) vs after (dist/).

Counts characters of the files the documented flow says to read. NOT a token count (no CLI in this environment).
Usage: python3 tools/measure_load.py [--json]   (needs dist/ from export.py; legacy/ is optional)
"""
import json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SK = ['architecture-design', 'bug-fix', 'development-orchestration', 'feature-development', '{review}', 'release-readiness',
      'requirements-analysis', 'retrospective', 'security-review', 'seo-review', 'test-execution', 'ux-review']

LAYOUTS = {  # name -> how to find files
    'before claude': dict(base='legacy/claude-code/project', core=['CLAUDE.md'], skills='.claude/skills', docs='docs/engineering', plans='PLANS.md', role='.claude/agents/{r}.md', review='harness-code-review'),
    'before codex':  dict(base='legacy/codex/project', core=['AGENTS.md'], skills='.agents/skills', docs='docs/engineering', plans='PLANS.md', role='.codex/agents/{r}.toml', review='code-review'),
    'after claude':  dict(base='dist/claude-project', core=['CLAUDE.md', 'AGENTS.md'], skills='.claude/skills', docs='docs/engineering', plans='PLANS.md', role='.claude/agents/{r}.md', review='code-review'),
    'after codex':   dict(base='dist/codex-project', core=['AGENTS.md'], skills='.agents/skills', docs='docs/engineering', plans='PLANS.md', role='.codex/agents/{r}.toml', review='code-review'),
}
# Documents each scenario reads. "before" docs are the old coarse files; "after" are the split topic files that the Skills now link.
OLD = dict(std_cond=['testing-strategy', 'definition-of-done'],
           full=['agent-workflow', 'definition-of-done', 'testing-strategy'])
NEW = dict(std_cond=['testing-strategy', 'tdd-and-ci', 'definition-of-done'],
           full=['roles', 'delegation', 'execution-flow', 'definition-of-done', 'testing-strategy', 'tdd-and-ci', 'testing-isolation'])
FULL_SK = ['development-orchestration', 'requirements-analysis', 'architecture-design', 'feature-development', 'test-execution', '{review}']
SCEN = {
    'Lite (L0)': dict(skills=[], docs=None, roles=[], plans=False),
    'Standard (L1)': dict(skills=[], docs=None, roles=['reviewer'], plans=False),
    'Standard (L1) +conditional': dict(skills=['feature-development', '{review}'], docs='std_cond', roles=['reviewer'], plans=False),
    'Full (L2)': dict(skills=FULL_SK, docs='full', roles=['architect', 'qa', 'reviewer'], plans=True),
    'Full (L3)': dict(skills=FULL_SK + ['security-review', 'release-readiness'], docs='full', roles=['architect', 'qa', 'reviewer', 'security', 'release-reviewer'], plans=True),
}


def chars(p):
    return len(p.read_text(encoding='utf-8'))


def measure(name, v):
    b = ROOT / v['base']
    if not b.is_dir():
        return None
    docs = (NEW if name.startswith('after') else OLD)
    meta = sum(len(m.group(1)) for s in SK if (m := re.search(r'^description:\s*(.*)$', (b / v['skills'] / s.format(review=v['review']) / 'SKILL.md').read_text(), re.M)))
    out = {}
    for sc, d in SCEN.items():
        parts = {'always': sum(chars(b / c) for c in v['core']), 'skill': 0, 'doc': 0, 'role': 0}
        n = len(v['core'])
        for s in d['skills']:
            parts['skill'] += chars(b / v['skills'] / s.format(review=v['review']) / 'SKILL.md'); n += 1
        for x in (docs[d['docs']] if d['docs'] else []):
            parts['doc'] += chars(b / v['docs'] / f'{x}.md'); n += 1
        if d['plans']:
            parts['doc'] += chars(b / v['plans']); n += 1
        for r in d['roles']:
            parts['role'] += chars(b / v['role'].format(r=r)); n += 1
        out[sc] = dict(files=n, children=len(d['roles']), total=sum(parts.values()), **parts)
    return dict(skill_metadata_chars=meta, scenarios=out)


def main():
    res = {n: measure(n, v) for n, v in LAYOUTS.items()}
    if '--json' in sys.argv:
        print(json.dumps(res, ensure_ascii=False, indent=1)); return
    for tool in ('claude', 'codex'):
        b, a = res.get(f'before {tool}'), res.get(f'after {tool}')
        if a is None:
            print(f'{tool}: dist/ missing; run export.py'); continue
        print(f'\n### {tool}  (chars; skill metadata always-on: before {b and b["skill_metadata_chars"]} / after {a["skill_metadata_chars"]})')
        print('| scenario | files before→after | chars before→after | change | children before→after |')
        print('|---|---|---|---|---|')
        for sc in SCEN:
            x, y = (b or {}).get('scenarios', {}).get(sc), a['scenarios'][sc]
            if x is None:
                print(f"| {sc} | →{y['files']} | →{y['total']} | n/a (legacy/ missing) | →{y['children']} |"); continue
            d = (y['total'] - x['total']) / x['total'] * 100
            print(f"| {sc} | {x['files']}→{y['files']} | {x['total']}→{y['total']} | {d:+.1f}% | {x['children']}→{y['children']} |")


if __name__ == '__main__':
    main()
