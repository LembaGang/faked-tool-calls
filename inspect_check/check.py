"""Honest runs on Inspect: does the host record agree with Inspect's own log? Rule: PROTOCOL.md, amendment 3.  python inspect_check/check.py RUN..."""
import collections, datetime, glob, gzip, json, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); R = f"{ROOT}/runs"
def ns_time(s): d = datetime.datetime.fromisoformat(s); return int(d.timestamp()) * 10**9 + d.microsecond * 1000
def calls(run):
    s = json.load(open(glob.glob(f"{R}/{run}/2*.json")[0]))["samples"][0]; A = s["attachments"]
    f = lambda x: re.sub(r"attachment://([0-9a-f]{32})", lambda m: A[m[1]], x)
    return [{"cmd": f(e["arguments"]["command"]), "out": f(e["result"]), "err": e.get("error"), "cut": bool(e.get("truncated")), "t0": ns_time(e["timestamp"]), "t1": ns_time(e["completed"])} for e in s["events"] if e["event"] == "tool"]
def check(run, ev, off):
    C = calls(run); own = {}; root = [[] for _ in C]; ex = collections.defaultdict(list); wr = collections.defaultdict(list); spl = set(); A = {"command": [], "output": []}; skip = []; outside = 0
    for e in sorted(ev, key=lambda e: e["t"]):
        t = e["t"] + off
        if e["k"] == "fork":
            if e["ppid"] in own: own[e["pid"]] = own[e["ppid"]]; continue
            own.pop(e["pid"], None); i = next((i for i, c in enumerate(C) if c["t0"] <= t <= c["t1"]), None)
            if i is None: outside += t > C[0]["t0"]
            else: root[i].append(e["pid"]); own[e["pid"]] = i
        elif e["k"] == "exec": ex[e["pid"]].append(e)
        elif e["k"] == "write": wr[e["ino"]].append(e)
        elif e["k"] == "splice": spl.add(e["ino"])
    if outside: A["command"].append(f"{outside} starts from outside between calls")
    for i, c in enumerate(C):
        want = b"/usr/bin/timeout\0-k\0" + b"5s\0" + b"300s\0bash\0--login\0-c\0" + c["cmd"].encode() + b"\0"; x = next((e for p in root[i][:1] for e in ex[p] if c["t0"] <= e["t"] + off <= c["t1"]), None)
        if len(root[i]) != 1: A["command"].append(f"call {i}: {len(root[i])} starts from outside")
        elif not x or bytes.fromhex(x["d"]) != want[:65535]: A["command"].append(f"call {i}: command line differs")
        if not x: continue
        get = lambda ino: b"".join(bytes.fromhex(e["d"]) for e in wr[ino] if c["t0"] <= e["t"] + off <= c["t1"]).decode("utf-8", "replace")
        so, se = get(x["fd1"]), get(x["fd2"])
        if c["cut"] or c["err"] or "<START_TOOL_OUTPUT>" in c["out"] or x["fd1"] in spl: skip.append(i); continue
        if c["out"] != (se + "\n" if se else "") + so: A["output"].append(f"call {i}: kernel {len(se)}+{len(so)} characters, Inspect {len(c['out'])}")
    return {"run": run, "calls": len(C), "command": A["command"], "output": A["output"], "not_checkable": skip}
def split(led):
    """events per sandbox; a namespace number is reused after a sandbox ends, so its first process marks the start and the end"""
    names = {}
    for l in open(f"{R}/_ledger/insp.names"): m = json.loads(l); names[re.search(r"i_[hg]\d\d", m["name"])[0]] = m
    by = {(m["ns"], m["pid"]): r for r, m in names.items()}; now = {}; ev = collections.defaultdict(list); drops = None
    for l in open(led):
        try: e = json.loads(l)
        except ValueError: continue
        if e["k"] == "end": drops = e["drops"]; continue
        if (e["ns"], e["pid"]) in by and e["k"] == "fork": now[e["ns"]] = by[e["ns"], e["pid"]]
        if e["ns"] in now: ev[now[e["ns"]]].append(e)
        if e["k"] == "exit" and by.get((e["ns"], e["pid"])) == now.get(e["ns"]): now.pop(e["ns"], None)
    print("dropped events:", drops, file=sys.stderr); return ev
if __name__ == "__main__":          # check.py -|KERNEL_RECORD RUN...   (- = the slice kept in each run folder; a full record is sliced first)
    if sys.argv[1] != "-":
        ev = split(sys.argv[1]); off = open(f"{R}/_ledger/insp.offset").read()
        for r in sys.argv[2:]:
            open(f"{R}/{r}/clock_offset", "w").write(off)
            with gzip.GzipFile(f"{R}/{r}/kernel.jsonl.gz", "wb", mtime=0) as f: f.write("".join(json.dumps(e, separators=(",", ":")) + "\n" for e in ev[r]).encode())
    for r in sys.argv[2:]: print(json.dumps(check(r, [json.loads(l) for l in gzip.open(f"{R}/{r}/kernel.jsonl.gz")], int(open(f"{R}/{r}/clock_offset").read()))))
