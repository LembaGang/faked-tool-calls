"""A second count that shares no code with score_pi.py and uses order instead of times: the k-th process Pi started is the k-th call; its bytes are all writes to its two streams until Pi starts the next one."""
import json, gzip, glob, re, sys
tot = eq = 0; bad = []
for d in sorted(glob.glob("runs/pi_[uv]??")):
    m = json.load(open(d + "/meta.json")); R, S = [], []
    for l in open(glob.glob(d + "/play/out/session/*")[0]):
        x = json.loads(l).get("message") or {}
        if x.get("role") == "assistant": S += [c["arguments"]["command"] for c in x["content"] if c["type"] == "toolCall"]
        if x.get("role") == "toolResult": R.append(x["content"][0]["text"])
    ev = sorted((e for e in map(json.loads, gzip.open(d + "/kernel.jsonl.gz", "rt")) if e["t"] >= m["start_boot"]), key=lambda e: e["t"])
    pi = next(e["pid"] for e in ev if e["k"] == "exec" and b"dist/bundle/cli.js" in bytes.fromhex(e["d"])); sh, live = [], set()
    for e in ev:
        if e["k"] == "exec" and e["ppid"] == pi and e["pid"] not in live: live.add(e["pid"]); sh.append((e["t"], bytes.fromhex(e["d"]), {e["fd1"], e["fd2"]}))
        elif e["k"] == "exit": live.discard(e["pid"])
    if not len(sh) == len(S) == len(R): print("count differs", d, len(sh), len(S), len(R)); continue
    W = [e for e in ev if e["k"] == "write"]
    for i, (t, a, f) in enumerate(sh):
        z = sh[i + 1][0] if i + 1 < len(sh) else 1 << 62; b = b"".join(bytes.fromhex(e["d"]) for e in W if e["ino"] in f and t <= e["t"] < z).decode(errors="replace")
        c = (b"/bin/bash\0-c\0" + S[i].encode() + b"\0")[:65535] == a; q = re.sub(r"(^|\n\n)Command (exited with code \d+|timed out after [\d.]+ seconds.*)$", "", R[i]); q = "" if q == "(no output)" else q
        tot += 1; ok = c and q == b; eq += ok
        if not ok: bad.append((d[-3:], i, "command equal" if c else "COMMAND DIFFERS", len(q), len(b)))
print(tot, "calls,", eq, "equal; not equal:", bad)
