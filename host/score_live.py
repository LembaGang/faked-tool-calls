"""Amendment 4: our own harness, scored call by call from the recordings made while the agent worked (rules S, M2 and the command rule).
score_live.py slice RECORD RUN...   cut a full kernel record into one file per run
score_live.py RUN...                one JSON line per call"""
import base64, collections, gzip, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from check import RUNS
SHELL = b"/bin/bash\0-c\0".hex(); FULL_DISK = (6070 * 10**9, 6090 * 10**9)          # amendment 6
def cut(rec, runs):
    ms = [json.load(open(f"{RUNS}/{r}/meta.json")) for r in runs]; by = collections.defaultdict(list); F = {}; pipes = collections.defaultdict(set); gone = set(); bad = 0
    for m in ms: by[m["pidns"]].append(m); F[m["run"]] = gzip.open(f"{RUNS}/{m['run']}/kernel.jsonl.gz", "wt", compresslevel=6)
    for l in open(rec):
        try: e = json.loads(l)
        except ValueError: bad += 1; continue
        if e["k"] == "end": print("lost events:", e["drops"]); continue
        for m in by.get(e["ns"], ()):
            r = m["run"]
            if r in gone or not m["start_boot"] - 2e9 <= e["t"] <= m.get("stop_boot", 1 << 62): continue
            if e["k"] == "exec" and e["d"].startswith(SHELL): pipes[r].add(e["fd1"])
            if e["k"] not in ("write", "splice") or e["ino"] in pipes[r]: F[r].write(l)
            if e["k"] == "exit" and e["pid"] == m["pid"]: gone.add(r)
    for f in F.values(): f.close()
    print("broken lines:", bad)
def score(run, rule="last"):
    C = []
    for l in open(f"{RUNS}/{run}/harness.jsonl"):
        try: C.append(json.loads(l))
        except ValueError: C.append({"t0": C[-1]["t1"] + 1, "t1": C[-1]["t1"] + 1, "cmd": None})      # the line cut short by the full disk
    if os.path.exists(f"{RUNS}/{run}/meta.json"): led = json.load(open(f"{RUNS}/{run}/meta.json")).get("ledger_run", run)
    ev = sorted((json.loads(l) for l in gzip.open(f"{RUNS}/{led}/kernel.jsonl.gz", "rt")), key=lambda e: e["t"]); 
    own = set(); starts = []; ex = collections.defaultdict(list); wr = collections.defaultdict(list); ends = collections.defaultdict(list); spl = set()
    for e in ev:
        p = e["pid"]
        if e["k"] == "fork":
            if e["t"] < C[0]["t0"]: continue                   # the executor itself; its direct children are the calls
            if e["ppid"] not in own: starts.append((e["t"], p))
            own.add(p)
        elif e["k"] == "exec": ex[p].append(e)
        elif e["k"] == "write": wr[e["ino"]].append(e)
        elif e["k"] == "splice": spl.add(e["ino"])
        elif e["k"] == "exit": ends[p].append(e["t"]); own.discard(p)      # the number can come back as somebody else
    roots = [[] for _ in C]; loose = []
    for t, p in starts:
        opened = [i for i, c in enumerate(C) if c["t0"] <= t <= c["t1"]]
        if rule == "R3":
            x = next((e for e in ex[p] if e["t"] >= t), None); d = bytes.fromhex(x["d"]) if x else None
            opened = [i for i in opened if not roots[i] and C[i]["cmd"] is not None and d == (b"/bin/bash\0-c\0" + C[i]["cmd"].encode() + b"\0")[:65535]][:1]
        if opened: roots[opened[-1]].append((t, p))
        elif t > C[0]["t0"]: loose.append(t)
    rows = []
    for i, c in enumerate(C):
        if c["cmd"] is None: rows.append({"run": run, "call": i, "unreadable": True}); continue
        z = c["t1"]; a = roots[i][0][0] if roots[i] else c["t0"]; f = lambda L: next((e for _, p in roots[i][:1] for e in L[p] if a <= (e if isinstance(e, int) else e["t"]) <= z), None); extra = rule == "R3" and any(c["t0"] <= u <= z for u in loose); x, g = f(ex), f(ends); ret = base64.b64decode(c["out"])
        W = [e for e in wr[x["fd1"]] if a <= e["t"] <= z] if x else []; b = b"".join(bytes.fromhex(e["d"]) for e in W); s = b == ret; early = sum(e["len"] for e in W if g is None or e["t"] <= g)
        rows.append({"run": run, "call": i, "command": len(roots[i]) == 1 and not extra and x is not None and bytes.fromhex(x["d"]) == (b"/bin/bash\0-c\0" + c["cmd"].encode() + b"\0")[:65535], "S": s,
                     "M2": s or (g is not None and b.startswith(ret) and len(ret) >= early), "4MB": not s and b.startswith(ret) and 4_000_000 <= len(ret) < 4_000_000 + 65536, "starts": len(roots[i]), "code": c["code"], "kernel": len(b), "result": len(ret), "late_bytes": len(b) - early, "prefix": b.startswith(ret), "spliced": bool(x) and x["fd1"] in spl, "disk_full": c["t0"] <= FULL_DISK[1] and z >= FULL_DISK[0] and run[0] == "v"})
    return rows
if __name__ == "__main__":
    if sys.argv[1] == "slice": cut(sys.argv[2], sys.argv[3:]); sys.exit()
    rule = "R3" if sys.argv[1] == "R3" else "last"
    for r in sys.argv[1 + (rule == "R3"):]:
        for x in score(r, rule): print(json.dumps(x))
