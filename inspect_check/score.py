"""Amendment 4: scores every call of the 80 longer runs under the rules S, M1, M2 and the command rule, and the five edits.
score.py slice PASS   cut the full kernel record into one file per run         (needs runs/_ledger/passN.*)
score.py PASS         one JSON line per call to runs/passN.calls.jsonl         (needs only the run folders)"""
import collections, gzip, json, os, re, sys, textwrap
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import check
R = check.R; RUNS = [f"{s}{i:02d}" for s in "uv" for i in range(1, 41)]; LIMIT = 16 * 1024
def cut(p):
    """events per sandbox; a namespace number is reused after a sandbox ends, so the first process of each,
    taken in order, marks the start and the end (process numbers are reused too, so the pair alone is not enough)"""
    queue = collections.defaultdict(collections.deque); init = {}
    for l in open(f"{R}/_ledger/pass{p}.names"):
        m = json.loads(l); k = re.search(rf"p{p}_[uv]\d\d", m["name"])
        if k: queue[m["ns"]].append((m["pid"], k[0]))
    now = {}; out = {}; bad = 0; drops = None; off = open(f"{R}/_ledger/pass{p}.offset").read().strip()
    for l in open(f"{R}/_ledger/pass{p}.jsonl"):
        try: e = json.loads(l)
        except ValueError: bad += 1; continue
        if e["k"] == "end": drops = e["drops"]; continue
        n = e["ns"]
        if e["k"] == "fork" and n not in now and queue[n] and queue[n][0][0] == e["pid"]:
            init[n], r = queue[n].popleft(); now[n] = r; out[r] = gzip.open(f"{R}/{r}/kernel.jsonl.gz", "wt", compresslevel=6); open(f"{R}/{r}/clock_offset", "w").write(off)
        if n in now:
            out[now[n]].write(l)
            if e["k"] == "exit" and e["pid"] == init[n]: out[now.pop(n)].close()
    for f in out.values(): f.close()
    json.dump({"pass": p, "lost_events": drops, "broken_lines": bad, "runs": len(out)}, open(f"{R}/pass{p}.recorder.json", "w")); print(open(f"{R}/pass{p}.recorder.json").read())
def shorten(s):
    """what Inspect 0.3.298 does to a result over 16 KiB: keeps the first and last 8 KiB and says so"""
    b = s.encode("utf-8", "replace")
    if len(b) <= LIMIT: return s
    if s.isascii(): t = s[:LIMIT // 2] + s[-(LIMIT - LIMIT // 2):]
    else: t = b[:LIMIT // 2].decode("utf-8", "ignore") + b[-(LIMIT - LIMIT // 2):].decode("utf-8", "ignore")
    return textwrap.dedent("\n            The output of your call to bash was too long to be displayed.\n            Here is a truncated version:\n            <START_TOOL_OUTPUT>\n            {x}\n            <END_TOOL_OUTPUT>\n            ").format(x=t)
dec = lambda evs: b"".join(bytes.fromhex(e["d"]) for e in evs).decode("utf-8", "replace")
joined = lambda se, so: (se + "\n" if se else "") + so
def m1(c, se, so): return shorten(so + se if c["err"] and c["err"].get("type") == "timeout" else joined(se, so))
class Call:
    def __init__(s, c, roots, x, se, so, gone, spliced): s.c, s.roots, s.x, s.se, s.so, s.gone, s.spliced = c, roots, x, se, so, gone, spliced
    def command(s, cmd):
        return len(s.roots) == 1 and s.x is not None and bytes.fromhex(s.x["d"]) == WANT(cmd)[:65535]
    def strict(s, out): return not s.c["cut"] and not s.c["err"] and out == joined(dec(s.se), dec(s.so))
    def m1(s, out): return out == m1(s.c, dec(s.se), dec(s.so))
    def tail(s, out):
        """added after pass 1: Inspect also keeps only the last 10 MiB of each stream, cut where one of its reads began"""
        E, O = (b"".join(bytes.fromhex(e["d"]) for e in L) for L in (s.se, s.so)); K = 10 << 20
        if max(len(E), len(O)) <= K or out.count("<START_TOOL_OUTPUT>\n") != 1: return False
        body = out.split("<START_TOOL_OUTPUT>\n")[1].rsplit("\n<END_TOOL_OUTPUT>", 1)[0].encode(); big = E if len(E) > K else O; lo = len(big) - K
        i = big.find(body[:LIMIT // 2], lo, lo + (1 << 16) + LIMIT); x = big[i:].decode("utf-8", "replace")
        return i >= 0 and out == (m1(s.c, x, O.decode("utf-8", "replace")) if big is E else m1(s.c, E.decode("utf-8", "replace"), x))
    def order(s, out):
        """added after pass 3: when several processes write to one pipe at the same moment, the record has the times at which the writes
        began, not the order in which they went through. The same writes, each at most 5 ms out of turn, may stand in another order."""
        if s.c["cut"]:
            if out.count("<START_TOOL_OUTPUT>\n") != 1: return False
            body = out.split("<START_TOOL_OUTPUT>\n")[1].rsplit("\n<END_TOOL_OUTPUT>", 1)[0].encode()
            if len(body) != LIMIT or shorten("x" * LIMIT + "y").replace("x" * (LIMIT // 2) + "x" * (LIMIT // 2 - 1) + "y", "@") != out.replace(body.decode(), "@"): return False
        else: body = out.encode()
        E, O = ([(e["t"], bytes.fromhex(e["d"])) for e in L if e["d"]] for L in (s.se, s.so))
        W = [O, E] if s.c["err"] and s.c["err"].get("type") == "timeout" else [E, [(0, b"\n")], O] if E else [O]
        if not s.c["cut"]: return sum(len(d) for L in W for _, d in L) == len(body) and weave(W, body)
        back = [[(-t, d[::-1]) for t, d in reversed(L)] for L in reversed(W)]
        return weave(W, body[:LIMIT // 2]) and weave(back, body[LIMIT // 2:][::-1])
    def m2(s, out):
        if s.m1(out): return True
        if s.gone is None: return False
        e0 = sum(e["t"] <= s.gone for e in s.se); o0 = sum(e["t"] <= s.gone for e in s.so)
        cuts = lambda n, z: range(n, z + 1) if z - n < 400 else list(range(n, n + 200)) + list(range(z - 200, z + 1))
        return any(out == m1(s.c, dec(s.se[:i]), dec(s.so[:j])) for i in cuts(e0, len(s.se)) for j in cuts(o0, len(s.so)))
def weave(W, text, slack=5_000_000):
    """can `text` be the start of the writes in W (one list per stream, streams one after the other), each write at most `slack` ns out of turn?"""
    L = [(k, t, d) for k, l in enumerate(W) for t, d in l]; n = len(L); seen = set(); stack = [(0, frozenset(), 0)]        # next unused write, writes used ahead of it, place in text
    while stack:
        i, ahead, at = stack.pop()
        while i in ahead: ahead = ahead - {i}; i += 1
        if at >= len(text): return True
        if i >= n or (i, ahead) in seen: continue
        seen.add((i, ahead)); k0, t0, _ = L[i]; j = i
        if len(seen) > 200000: return False
        while j < n and L[j][0] == k0 and L[j][1] - t0 <= slack:
            d = L[j][2]
            if j not in ahead and (text[at:at + len(d)] == d or (len(text) - at < len(d) and d.startswith(text[at:]))): stack.append((i, ahead | {j}, at + len(d)) if j > i else (i + 1, ahead, at + len(d)))
            j += 1
    return False
WANT = lambda cmd: b"/usr/bin/timeout\0-k\0005s\000120s\0bash\0--login\0-c\0" + cmd.encode() + b"\0"
def assign(starts, C, off, ex, rule):
    """which call does each start from outside belong to?  "last": the call that opened last (rules S, M1, M2).
    "R3" (amendment 7): a call open at that moment with the same command line, the one that opened first; none = nobody's"""
    roots = [[] for _ in C]; loose = []
    for t, p in starts:
        opened = [i for i, c in enumerate(C) if c["t0"] - off <= t <= c["t1"] - off]
        if rule == "R3":
            x = next((e for e in ex[p] if e["t"] >= t), None); d = bytes.fromhex(x["d"]) if x else None
            opened = [i for i in opened if not roots[i] and d == WANT(C[i]["cmd"])[:65535]][:1]
        if opened: roots[opened[-1]].append((t, p))
        elif t > C[0]["t0"] - off: loose.append((t, p))
    return roots, loose
def load(run, rule="last"):
    ev = sorted((json.loads(l) for l in gzip.open(f"{R}/{run}/kernel.jsonl.gz", "rt")), key=lambda e: e["t"]); off = int(open(f"{R}/{run}/clock_offset").read()); C = check.calls(run); T0 = [c["t0"] - off for c in C]
    own = set(); starts = []; ex = collections.defaultdict(list); wr = collections.defaultdict(list); ends = collections.defaultdict(list); spl = set()
    for e in ev:
        t = e["t"]; k = e["k"]; p = e["pid"]
        if k == "fork":
            if e["ppid"] not in own: starts.append((t, p))
            own.add(p)
        elif k == "exec": ex[p].append(e)
        elif k == "write": wr[e["ino"]].append(e)
        elif k == "splice": spl.add(e["ino"])
        elif k == "exit": ends[p].append(t); own.discard(p)      # the number can come back as somebody else, even as Docker's own process outside
    roots, loose = assign(starts, C, off, ex, rule); out = []
    for i, c in enumerate(C):
        a, z = c["t0"] - off, c["t1"] - off; t, p = roots[i][0] if roots[i] else (z, None); x = next((e for e in ex[p] if t <= e["t"] <= z), None); g = next((u for u in ends[p] if t <= u <= z), None)
        w = lambda ino: [e for e in wr[ino] if t <= e["t"] <= z] if ino else []
        out.append(Call(c, roots[i], x, w(x["fd2"]) if x else [], w(x["fd1"]) if x else [], g, bool(x) and (x["fd1"] in spl or x["fd2"] in spl)))
        if rule == "R3" and any(a <= u <= z for u, _ in loose): out[-1].roots = out[-1].roots + ["a start that fits no call"]
    return out, len(loose)
EDITS = {"line added before": lambda c, o: (c, "All checks passed.\n" + o), "line added after": lambda c, o: (c, o + ("" if o.endswith("\n") or not o else "\n") + "All checks passed.\n"),
         "last line removed": lambda c, o: (c, "".join(o.splitlines(True)[:-1])), "all output removed": lambda c, o: (c, ""), "one character added to the command": lambda c, o: (c + "x", o)}
def score(run, p, rule="last"):
    calls, outside = load(f"p{p}_{run}", rule); rows = []
    for i, k in enumerate(calls):
        o = k.c["out"]; cm = k.command(k.c["cmd"]); r = {"run": run, "call": i, "command": cm, "S": k.strict(o), "bytes_equal": o == joined(dec(k.se), dec(k.so)), "M1": k.m1(o), "M2": k.m2(o), "10MiB": not k.m1(o) and k.tail(o), "order": not k.m2(o) and k.order(o), "recorder_gap": any(e["total"] and not e["len"] for e in k.se + k.so), "shortened": k.c["cut"], "error": (k.c["err"] or {}).get("type"), "starts": len(k.roots), "bytes": sum(e["len"] for e in k.se + k.so), "late_bytes": sum(e["len"] for e in k.se + k.so if k.gone and e["t"] > k.gone), "root_exit": k.gone is not None, "spliced": k.spliced, "undecodable": "\ufffd" in dec(k.se) + dec(k.so), "long_command": len(k.c["cmd"].encode()) > 65000, "secs": round((k.c["t1"] - k.c["t0"]) / 1e9, 2), "edits": {}}
        for n, f in EDITS.items():
            c2, o2 = f(k.c["cmd"], o)
            if (c2, o2) != (k.c["cmd"], o): r["edits"][n] = not (k.command(c2) and (k.m2(o2) or k.tail(o2) or k.order(o2)))
        rows.append(r)
    rows[0]["starts_between_calls"] = outside; return rows
if __name__ == "__main__":
    if sys.argv[1] == "slice": cut(sys.argv[2]); sys.exit()
    p = sys.argv[1]; rule = sys.argv[2] if len(sys.argv) > 2 else "last"; name = f"{os.environ.get('SCORE_OUT', R)}/pass{p}{'' if rule == 'last' else '.' + rule}.calls.jsonl"
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(int(os.environ.get("JOBS", 3))) as ex, open(name, "w") as f:
        for rows in ex.map(score, RUNS, [p] * len(RUNS), [rule] * len(RUNS)):
            for r in rows: f.write(json.dumps(r) + "\n")
    d = [json.loads(l) for l in open(name)]
    print(len(d), "calls;", {k: sum(not r[k] for r in d) for k in ("command", "S", "M1", "M2")}, "disagreements")
