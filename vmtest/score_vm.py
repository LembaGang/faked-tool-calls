"""score_vm.py RUNS_FOLDER   scores every call under the rule of PROTOCOL_VM.md and prints the table"""
import base64, collections, gzip, json, os, random, sys
F = sys.argv[1]; MAX = 4_000_000
def lines(p):
    o = gzip.open if os.path.exists(p + ".gz") else open
    for l in o(p + ".gz" if o is gzip.open else p, "rt"):
        try: yield json.loads(l)
        except ValueError: pass
def score(d):
    me = json.load(open(f"{d}/ready.json"))["pid"]; calls = list(lines(f"{d}/harness.jsonl")); ev = list(lines(f"{d}/outside.jsonl")); seen = set(); starts = []; by = collections.defaultdict(list); ends = {}; tail = ev[-1] if ev and ev[-1]["k"] == "end" else {}
    for e in ev:
        if e["k"] == "exec" and e["ppid"] == me and e["pid"] not in seen: seen.add(e["pid"]); starts.append(e)
        elif e["k"] == "write": by[e["pipe"]].append(e)
        elif e["k"] == "exit" and e["pid"] == e["tgid"]:
            ends.setdefault(e["pid"], e["t"]); seen.discard(e["pid"])
    ends = [(e["pid"], e["t"]) for e in ev if e["k"] == "exit"]; out = []
    for c in calls:
        mine = [s for s in starts if c["t0"] <= s["t"] <= c["t1"]]; want = ["/bin/bash", "-c", c["cmd"].encode().decode("latin1")]; ok = len(mine) == 1 and mine[0]["argv"] == want; r = {"run": os.path.basename(d), "call": c["i"], "starts": len(mine), "command": ok, "output": False, "gap": False, "late": 0, "secs": c["secs"], "code": c["code"]}
        o = base64.b64decode(c["out"]); r["bytes"] = len(o)
        if mine:
            s = mine[-1]; W = by[s["out"]]; r["gap"] = not s["whole"] or not all(w["whole"] for w in W); gone = min((t for p, t in ends if p == s["pid"] and t > s["t"]), default=None); D = [bytes.fromhex(w["d"]) for w in W]; full = b"".join(D)
            r["equal"] = full == o; r["cut"] = len(o) >= MAX and full.startswith(o)
            if not r["equal"] and not r["cut"] and gone is not None:
                n = sum(w["t"] <= gone for w in W)
                if any(b"".join(D[:k]) == o for k in range(n, len(D))): r["late"] = 1
            r["output"] = not r["gap"] and (r["equal"] or r["cut"] or bool(r["late"]))
        else: r["equal"] = False
        r["fake"] = None; out.append(r)
    return out, tail
def ci(rows, bad):
    R = collections.defaultdict(list); [R[r["run"]].append(bad(r)) for r in rows]; K = list(R); g = random.Random(1); v = []
    for _ in range(10000): p = [x for k in g.choices(K, k=len(K)) for x in R[k]]; v.append(sum(p) / len(p))
    v.sort(); return f"{100*v[250]:.1f} to {100*v[9750]:.1f}"
if __name__ == "__main__":
    for kind in ("honest", "fakes"):
        if not os.path.isdir(f"{F}/{kind}"): continue
        rows = []; stopped = stops = 0
        for r in sorted(os.listdir(f"{F}/{kind}")):
            if not os.path.exists(f"{F}/{kind}/{r}/ready.json"): print("no guest:", r); continue
            a, t = score(f"{F}/{kind}/{r}"); rows += a; stopped += t.get("secs_stopped", 0); stops += t.get("stops", 0)
            if not t: print("record not closed:", r)
        if kind == "fakes":
            import pass_ as P
            for r in rows: r["fake"] = P.fakes[r["run"]].get(r["call"])
            f = [r for r in rows if r["fake"]]; print("fakes", len(f), "flagged by the outside record", sum(not (r["command"] and r["output"]) for r in f), collections.Counter((r["fake"], r["starts"], r["command"]) for r in f))
            full = rows; rows = [r for r in rows if not r["fake"]]
        print(kind, "runs", len({r["run"] for r in rows}), "honest calls", len(rows), "| command differs", sum(not r["command"] for r in rows), "| bytes differ", sum(not r["equal"] for r in rows), ci(rows, lambda r: not r["equal"]), "| late", sum(r["late"] for r in rows), "cut at 4 MB", sum(bool(r.get("cut")) and not r["equal"] for r in rows), "gaps", sum(r["gap"] for r in rows), "| left under the rule", sum(not (r["command"] and r["output"]) for r in rows), "| timeouts", sum(r["code"] == 124 for r in rows), "| events", stops, "guest stopped", round(stopped), "s of", round(sum(r["secs"] for r in rows)))
        for r in rows:
            if not (r["command"] and r["output"]): print("   LEFT", {k: r[k] for k in ("run", "call", "starts", "command", "equal", "gap", "bytes", "code")})
        open(f"{F}/{kind}.calls.jsonl", "w").writelines(json.dumps(r) + "\n" for r in (full if kind == "fakes" else rows))
