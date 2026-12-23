"""How slow: the same calls natively (the lab's own record), in the guest without the outside recorder ("plain"), and with it ("honest").  slow.py RUNS_DIR"""
import json, os, sys, statistics as S
R = sys.argv[1]; LAB = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
rd = lambda p: {e["i"]: e for e in map(json.loads, open(p))}
def cmp(name, A, B):
    p = [(a, b) for a, b in zip(A, B)]; q = sorted(b / a for a, b in p if a > 0)
    print(f"{name}: {len(p)} calls, {sum(a for a, _ in p):.0f} s -> {sum(b for _, b in p):.0f} s, {sum(b for _, b in p)/sum(a for a, _ in p):.1f}x in total, median call {S.median(q):.0f}x, middle half {q[len(q)//4]:.0f}x to {q[3*len(q)//4]:.0f}x")
def pairs(kind, base):
    A, B = [], []
    for r in sorted(os.listdir(f"{R}/{kind}")):
        p = f"{R}/{kind}/{r}/harness.jsonl"
        if not os.path.exists(p): continue
        g = rd(p); n = [json.loads(l) for l in open(f"{LAB}/runs/{r}/harness.jsonl")] if base == "native" else None; o = None if n else (rd(f"{R}/{base}/{r}/harness.jsonl") if os.path.exists(f"{R}/{base}/{r}/harness.jsonl") else {})
        for i, e in g.items():
            if n: A.append((n[i]["t1"] - n[i]["t0"]) / 1e9); B.append(e["secs"])
            elif i in o: A.append(o[i]["secs"]); B.append(e["secs"])
    return A, B
cmp("guest with recorder, against native", *pairs("honest", "native"))
if os.path.isdir(f"{R}/plain"): cmp("guest without recorder, against native", *pairs("plain", "native")); cmp("recorder added, same calls in the guest", *pairs("honest", "plain"))
