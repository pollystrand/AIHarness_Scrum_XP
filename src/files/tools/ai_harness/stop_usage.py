#!/usr/bin/env python3
"""Optional Claude Code Stop hook: record token and child-agent counts without spending a model turn.

Reads the hook JSON from stdin, sums usage from the session transcript, and writes
<cwd>/docs/engineering/metrics/usage/<session_id>.json (only if <cwd>/docs/engineering/ already exists).
Never blocks, never prints, never touches anything else. Works on Python 3.8+ (stdlib only).
Counts cover the parent transcript only; child-agent token usage is NOT included (unverified where it is stored).
The transcript is written asynchronously, so the last turn may be missing. Pass the file to
`metrics.py quick ... --usage-file <file>`; values are recorded as observed, never as proof.
"""
import json
import os
import re
import sys
import tempfile

SESSION = re.compile(r"[A-Za-z0-9_-]{1,80}\Z")
CHILD_TOOLS = ("Agent", "Task")  # the subagent tool was called Task in older versions
MAX_BYTES = 64 * 1024 * 1024


def usage_from_transcript(path):
    totals = {"input_tokens": 0, "output_tokens": 0, "cache_creation_input_tokens": 0, "cache_read_input_tokens": 0}
    seen, children, per_msg = set(), 0, {}
    if os.path.getsize(path) > MAX_BYTES:
        raise ValueError("transcript too large")
    with open(path, encoding="utf-8") as f:
        for line in f:
            try:
                row = json.loads(line)
            except ValueError:
                continue
            msg = row.get("message") if isinstance(row, dict) else None
            if not isinstance(msg, dict) or row.get("type") != "assistant" or row.get("isSidechain"):
                continue
            key = msg.get("id") or row.get("uuid")
            for block in msg.get("content") or []:
                if isinstance(block, dict) and block.get("type") == "tool_use" and block.get("name") in CHILD_TOOLS:
                    tid = block.get("id") or (key, len(seen))
                    if ("tool", tid) not in seen:
                        seen.add(("tool", tid))
                        children += 1
            u = msg.get("usage")
            if isinstance(u, dict):  # streamed messages repeat the same id with growing counts: keep the max per id
                cur = per_msg.setdefault(key, {k: 0 for k in totals})
                for k in totals:
                    v = u.get(k)
                    if isinstance(v, int) and not isinstance(v, bool) and v >= 0:
                        cur[k] = max(cur[k], v)
    for cur in per_msg.values():
        for k in totals:
            totals[k] += cur[k]
    totals["child_agents"] = children
    return totals


def run(payload):
    if payload.get("stop_hook_active"):
        return None
    sid, tpath, cwd = payload.get("session_id"), payload.get("transcript_path"), payload.get("cwd")
    if not (isinstance(sid, str) and SESSION.match(sid) and isinstance(tpath, str) and isinstance(cwd, str)):
        return None
    base = os.path.join(cwd, "docs", "engineering")
    if not os.path.isdir(base) or os.path.islink(base) or not os.path.isfile(tpath):
        return None  # not a product repo with records, or nothing to read
    data = usage_from_transcript(tpath)
    data.update({"schema": "usage-v1", "session_id": sid, "scope": "parent-transcript-only",
                 "source": "claude-code-stop-hook"})
    out_dir = os.path.join(base, "metrics", "usage")
    for d in (os.path.join(base, "metrics"), out_dir):  # never write through a symlinked directory
        if os.path.islink(d):
            return None
    os.makedirs(out_dir, exist_ok=True)
    if not os.path.realpath(out_dir).startswith(os.path.realpath(base) + os.sep):
        return None
    fd, tmp = tempfile.mkstemp(dir=out_dir, suffix=".tmp")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
        f.write("\n")
    dest = os.path.join(out_dir, sid + ".json")
    os.replace(tmp, dest)
    return dest


def self_test():
    with tempfile.TemporaryDirectory() as td:
        td = os.path.realpath(td)
        t = os.path.join(td, "t.jsonl")
        rows = [
            {"type": "user", "message": {"content": "hi"}},
            {"type": "assistant", "message": {"id": "m1", "usage": {"input_tokens": 10, "output_tokens": 5, "cache_read_input_tokens": 100},
                                              "content": [{"type": "tool_use", "id": "t1", "name": "Agent"}]}},
            {"type": "assistant", "message": {"id": "m1", "usage": {"input_tokens": 10, "output_tokens": 5, "cache_read_input_tokens": 100},
                                              "content": [{"type": "tool_use", "id": "t1", "name": "Agent"}]}},
            {"type": "assistant", "message": {"id": "m2", "usage": {"input_tokens": 1, "output_tokens": 2},
                                              "content": [{"type": "tool_use", "id": "t2", "name": "Task"}, {"type": "text", "text": "x"}]}},
            {"type": "assistant", "isSidechain": True, "message": {"id": "m3", "usage": {"input_tokens": 999, "output_tokens": 999}}},
            {"type": "assistant", "message": {"id": "m4", "usage": {"input_tokens": True, "output_tokens": -1}}},
        ]
        with open(t, "w", encoding="utf-8") as f:
            f.write("\n".join(json.dumps(r) for r in rows) + "\nnot json\n")
        u = usage_from_transcript(t)
        assert u == {"input_tokens": 11, "output_tokens": 7, "cache_creation_input_tokens": 0, "cache_read_input_tokens": 100,
                     "child_agents": 2}, u
        repo = os.path.join(td, "repo")
        os.makedirs(os.path.join(repo, "docs", "engineering"))
        p = {"session_id": "abc-123", "transcript_path": t, "cwd": repo}
        out = run(p)
        assert out and json.load(open(out))["child_agents"] == 2 and json.load(open(out))["schema"] == "usage-v1"
        assert run(dict(p, stop_hook_active=True)) is None, "must not act when stop_hook_active"
        assert run(dict(p, session_id="../x")) is None, "unsafe session id accepted"
        # streamed rows: later row with larger count wins; a symlinked usage dir is refused
        t2 = os.path.join(td, "t2.jsonl")
        with open(t2, "w", encoding="utf-8") as f:
            f.write(json.dumps({"type": "assistant", "message": {"id": "s", "usage": {"input_tokens": 5, "output_tokens": 1}}}) + "\n")
            f.write(json.dumps({"type": "assistant", "message": {"id": "s", "usage": {"input_tokens": 5, "output_tokens": 40}}}) + "\n")
        assert usage_from_transcript(t2)["output_tokens"] == 40
        evil = os.path.join(td, "evil"); os.makedirs(evil)
        repo2 = os.path.join(td, "repo2"); os.makedirs(os.path.join(repo2, "docs", "engineering", "metrics"))
        os.symlink(evil, os.path.join(repo2, "docs", "engineering", "metrics", "usage"))
        assert run(dict(p, cwd=repo2)) is None and not os.listdir(evil), "wrote through a symlinked directory"
        bare = os.path.join(td, "bare"); os.makedirs(bare)
        assert run(dict(p, cwd=bare)) is None and not os.path.exists(os.path.join(bare, "docs")), "must not create dirs in a non-product cwd"
        assert run(dict(p, transcript_path=os.path.join(td, "missing"))) is None
    print("PASS stop_usage: dedup, sidechain/bool/negative ignored, no-op guards, atomic sidecar write")


def main():
    if "--self-test" in sys.argv:
        self_test()
        return 0
    try:
        run(json.load(sys.stdin))
    except Exception:  # a hook must never disturb the session
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
