"""Amendment 10: Pi's own session file against the kernel record, call by call (command rule R3; output rules S, M1, M2, then clause "order").
score_pi.py slice RECORD   cut the full kernel record into one file per run;   score_pi.py [RUN...]   one JSON line per call"""
import collections, datetime, glob, gzip, json, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); RUNS = f"{ROOT}/runs"; names = lambda: sorted(os.path.basename(d) for d in glob.glob(f"{RUNS}/pi_[uv]??"))
NOTICE = re.compile(r"\n\n\[Showing (?:lines (\d+)-(\d+) of (\d+)(?: \(50\.0KB limit\))?|last ([\d.]+(?:B|KB|MB)) of line (\d+) \(line is ([\d.]+(?:B|KB|MB))\))\. Full output: (/tmp/pi-bash-[0-9a-f-]+\.log)\]$")
def cut(rec):
    by = collections.defaultdict(list); F = {}
    for r in names():
        m = json.load(open(f"{RUNS}/{r}/meta.json")) if os.path.exists(f"{RUNS}/{r}/meta.json") else {}
        if "stop_boot" not in m: print("not finished:", r); continue
        by[m["pidns"]].append(m); F[r] = gzip.open(f"{RUNS}/{r}/kernel.jsonl.gz", "wt", compresslevel=4)
    socks = collections.defaultdict(set); bad = 0
    for l in open(rec):
        try: e = json.loads(l)
        except ValueError: bad += 1; continue
        if e["k"] == "end": print("lost events:", e["drops"]); continue
        for m in by.get(e["ns"], ()):
            if not m["start_boot"] - 2e9 <= e["t"] <= m["stop_boot"] + 1e9: continue
            r = m["run"]
            if e["k"] == "exec" and e["d"].startswith(b"/bin/bash\0-c\0".hex()): socks[r] |= {e["fd1"], e["fd2"]}
            if e["k"] not in ("write", "splice") or e["ino"] in socks[r]: F[r].write(l)
    for f in F.values(): f.close()
    print("broken lines:", bad)
def tail(text):                                        # Pi's truncateTail: the last 2,000 lines or 51,200 bytes, whichever is hit first
    L = text.split("\n"); L = L[:-1] if L and L[-1] == "" else L; n = len(L)
    if n <= 2000 and len(text.encode()) <= 51200: return text, n
    out, size = [], 0
    for x in reversed(L):
        if len(out) >= 2000: break
        b = len(x.encode()) + (1 if out else 0)
        if size + b > 51200:
            room = 51200 - size - (1 if out else 0)
            if not out or (x.strip() and not any(y.strip() for y in out) and room > 0): out.append(x.encode()[-room:].decode(errors="ignore"))
            break
        out.append(x); size += b
    return "\n".join(reversed(out)), n
def weave(R, A, B, a0, b0, end=False):                 # is R made of a first part of A (at least a0 long) and one of B, each in its own order?  end=True: is R the last part of such a mix of all of A and B?
    if end: R, A, B = R[::-1], A[::-1], B[::-1]; a0 = b0 = 0
    S = {0}
    for k, c in enumerate(R):
        S = {i + 1 for i in S if i < len(A) and A[i] == c} | {i for i in S if k - i < len(B) and B[k - i] == c}
        if not S: return False
    return any(i >= a0 and len(R) - i >= b0 for i in S)
def writes(R, A, B, a0, b0):                            # is R whole writes of A and of B, each stream in its own order, at least the first a0 and b0 of them?
    S = {(0, 0, 0)}; seen = set(S)
    while S:
        N = set()
        for i, j, k in S:
            if k == len(R) and i >= a0 and j >= b0: return True
            for L, n, t in ((A, i, (1, 0)), (B, j, (0, 1))):
                if n < len(L) and R.startswith(L[n][2], k): N.add((i + t[0], j + t[1], k + len(L[n][2])))
        S = N - seen; seen |= S
    return False
def calls(run):
    f = glob.glob(f"{RUNS}/{run}/play/out/session/*.jsonl")
    if not f: return []
    C, by = [], {}
    for l in open(f[0]):
        m = json.loads(l).get("message") or {}
        if m.get("role") == "assistant":
            for c in m["content"]:
                if c["type"] == "toolCall": by[c["id"]] = {"cmd": c["arguments"]["command"], "timeout": c["arguments"].get("timeout"), "w0": m["timestamp"]}; C.append(by[c["id"]])
        elif m.get("role") == "toolResult": by[m["toolCallId"]] |= {"w1": m["timestamp"], "res": "".join(c["text"] for c in m["content"] if c["type"] == "text"), "err": m["isError"]}
    return C
dec = lambda b: b.decode(errors="replace").removeprefix("\ufeff")
def judge(c, W, x, g, code, took=None):
    """W: writes [(t, stream, bytes)] before the result; g: when the shell exited, code: with which status. Returns the first rule that accepts the result, or None."""
    res = c["res"]; status = None
    m = re.search(r"(?:^|\n\n)Command exited with code (\d+)$", res); t = re.search(r"(?:^|\n\n)Command timed out after ([\d.]+) seconds(\. The shell exited with code \d+ after [\d.]+ seconds, but background processes it started kept writing output until the timeout\.)?$", res)
    if c["err"] and m: status, body = int(m[1]), res[:m.start()]
    elif c["err"] and t: status, body = "timeout", res[:t.start()]
    else: status, body = 0, res
    n = NOTICE.search(body); cutoff = bool(n); shown = body[:n.start()] if n else body
    if status == "timeout" and (c["timeout"] is None or float(t[1]) != c["timeout"]): return None
    if status != "timeout" and status != code: return None
    if status == "timeout" and not t[2] and (code != 137 or (took is not None and took < c["timeout"])): return None      # Pi kills with signal 9, and not before the time is up
    if shown == "(no output)" and not W: shown = ""
    one = lambda ws: dec(b"".join(b for *_, b in ws)); A, B = ([w for w in ws if w[1] == x["fd1"]] for ws in (W, W)); B = [w for w in W if w[1] != x["fd1"]]
    def exact(ws):
        s = one(ws); u, lines = tail(s); 
        return (u == shown and int(n[3] or n[5]) == lines) if cutoff else s == shown
    if cutoff and n[1] and shown.count("\n") + (not shown.endswith("\n")) != int(n[2]) - int(n[1]) + 1: return None      # as many lines as the notice says
    if exact(W): return "M1 shortened" if cutoff else "M1 timeout" if status == "timeout" else "S"
    def mix(a, b, a0, b0):
        a, b = one(a), one(b)
        lines = (a.count("\n") + b.count("\n") + (not (a + b).endswith("\n")), ) if a and b else (len(a or b) and (a or b).count("\n") + (not (a or b).endswith("\n")), )
        return abs(int(n[3] or n[5]) - lines[0]) <= 1 and (weave(shown + "\n", a, b, 0, 0, True) or weave(shown, a, b, 0, 0, True))
    if (mix(A, B, 0, 0) if cutoff else writes(shown.encode(), A, B, len(A), len(B))): return "M1 streams"
    if g is not None:
        ea, eb = [w for w in A if w[0] <= g], [w for w in B if w[0] <= g]
        if len(ea) + len(eb) < len(W):
            if not cutoff and writes(shown.encode(), A, B, len(ea), len(eb)): return "M2 late"
            if cutoff and any(mix(A[:i], B[:j], 0, 0) for i in range(len(ea), len(A) + 1) for j in range(len(eb), len(B) + 1)): return "M2 late"
    if not cutoff and len(W) < 4000:                   # clause "order": writes of one stream that began within 5 ms of each other may have gone through in another order
        P = [w for w in W]; s = b"".join(b for *_, b in P); left = shown.encode(); used = [False] * len(P); i = 0; ok = True
        while left and ok:
            ok = False
            while i < len(P) and used[i]: i += 1
            for j in range(i, len(P)):
                if P[j][0] > P[i][0] + 5e6: break
                if not used[j] and left.startswith(P[j][2]): used[j] = ok = True; left = left[len(P[j][2]):]; break
        if ok and all(used): return "order"
    return None
def load(run):
    m = json.load(open(f"{RUNS}/{run}/meta.json")); C = calls(run); off = m["wall0"]
    for c in C: c["t0"] = c["w0"] * 10**6 - off - 10**6; c["t1"] = (c["w1"] + 1) * 10**6 - off + 10**6 if "w1" in c else m["stop_boot"]
    ev = sorted((json.loads(l) for l in gzip.open(f"{RUNS}/{run}/kernel.jsonl.gz", "rt")), key=lambda e: e["t"]); ex = collections.defaultdict(list); ends = collections.defaultdict(list); wr = collections.defaultdict(list); spl = set(); pi = None; forks = []
    for e in ev:
        if e["k"] == "exec":
            ex[e["pid"]].append(e)
            if pi is None and e["t"] >= m["start_boot"] and b"/pi-coding-agent/dist/bundle/cli.js" in bytes.fromhex(e["d"]): pi = e["pid"]
        elif e["k"] == "exit": ends[e["pid"]].append(e)
        elif e["k"] == "write": wr[e["ino"]].append(e)
        elif e["k"] == "splice": spl.add(e["ino"])
        elif e["k"] == "fork" and e["ppid"] == pi: forks.append((e["t"], e["pid"]))
    return m, C, ex, ends, wr, spl, forks
def score(run, edit=None):
    m, C, ex, ends, wr, spl, forks = load(run); got = [[] for _ in C]; stray = []
    for t, p in forks:
        x = next((e for e in ex[p] if e["t"] >= t), None); d = bytes.fromhex(x["d"]) if x else None
        i = next((i for i, c in enumerate(C) if not got[i] and c["t0"] <= t <= c["t1"] and d == (b"/bin/bash\0-c\0" + c["cmd"].encode() + b"\0")[:65535]), None)
        if i is None: stray.append((t, d))
        else: got[i].append((t, p, x))
    rows = []
    for i, c in enumerate(C):
        r = {"run": run, "call": i, "command": bool(got[i]) and not any(c["t0"] <= t <= c["t1"] for t, _ in stray), "rule": None}
        if got[i] and "res" in c:
            t, p, x = got[i][0]; e = next((e for e in ends[p] if e["t"] >= t), None); g = e and e["t"]; code = None if e is None else (e["code"] >> 8 & 255) or (128 + (e["code"] & 127) if e["code"] & 127 else 0)
            W = [w for k in {x["fd1"], x["fd2"]} for w in wr[k] if t <= w["t"] <= c["t1"]]; W.sort(key=lambda w: w["t"]); miss = [w for w in W if w["len"] == 0 and w["total"] > 0]
            V = [(w["t"], w["ino"], bytes.fromhex(w["d"])) for w in W]; r |= {"rule": judge(c, V, x, g, code, (c["t1"] - c["t0"]) / 1e9), "code": code, "kernel": sum(len(v[2]) for v in V), "result": len(c["res"]), "unread_writes": len(miss), "spliced": bool({x["fd1"], x["fd2"]} & spl), "late_bytes": sum(len(v[2]) for v in V if g and v[0] > g), "ms": round((c["t1"] - c["t0"]) / 1e6)}
            r["edits"] = edits(c, V, x, g, code, (c["t1"] - c["t0"]) / 1e9)
        rows.append(r)
    if stray: rows.append({"run": run, "call": -1, "stray": [(t, (d or b"")[:200].decode(errors="replace")) for t, d in stray]})
    return rows
def edits(c, V, x, g, code, took):                          # four mechanical edits of the logged output (the command is compared byte for byte, so an edit there always shows); True = noticed
    m = re.search(r"((?:^|\n\n)\[Showing [^\n]*\])?((?:^|\n\n)Command (?:exited with code|timed out after) [^\n]*)?$", c["res"]); body, rest = c["res"][:m.start()], c["res"][m.start():]; out = {}
    if body == "(no output)": body = ""
    def try_(k, b): out[k] = judge(c | {"res": (b or ("(no output)" if not c["err"] else "")) + (rest if b else rest.lstrip("\n"))}, V, x, g, code, took) in (None, "order")
    try_("line before", "all checks passed\n" + body); try_("line after", body + ("" if body.endswith("\n") or not body else "\n") + "all checks passed\n")
    if body: L = body.rstrip("\n").split("\n"); try_("last line removed", "\n".join(L[:-1]) + ("\n" if len(L) > 1 else "")); try_("all output removed", "")
    return out
if __name__ == "__main__":
    if sys.argv[1:2] == ["slice"]: cut(sys.argv[2]); sys.exit()
    for r in sys.argv[1:] or names():
        for x in score(r): print(json.dumps(x))
