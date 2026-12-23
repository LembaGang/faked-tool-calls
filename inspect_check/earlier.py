"""The 24 earlier Inspect runs (amendment 3, 220 calls, time limit 300 s) scored under the rules of amendment 4."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import score
W = score.WANT; score.WANT = lambda c: W(c).replace(b"120s", b"300s"); n = {k: [] for k in ("command", "S", "M1", "M2")}; t = 0
for r in sorted(x for x in os.listdir(score.R) if x.startswith("i_")):
    for i, k in enumerate(score.load(r)[0]):
        t += 1; o = k.c["out"]
        for a, b in (("command", k.command(k.c["cmd"])), ("S", k.strict(o)), ("M1", k.m1(o)), ("M2", k.m2(o))):
            if not b: n[a].append(f"{r} call {i}")
print(t, "calls; disagreements:", n)
