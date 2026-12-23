"""Controls asked for by a reviewer: three wrong logs the first version of the Pi scorer would have passed. None may pass now."""
import os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import score_pi as s
R = random.Random(1); N = {"failed call relabelled as timed out": [0, 0], "two streams mixed inside their writes": [0, 0], "first line of a shortened result removed": [0, 0]}
for run in s.names():
    m, C, ex, ends, wr, spl, forks = s.load(run); k = 0
    for t, p in forks:
        x = next(e for e in ex[p] if e["t"] >= t); c = C[k]; k += 1; e = next(e for e in ends[p] if e["t"] >= t); code = (e["code"] >> 8 & 255) or (128 + (e["code"] & 127) if e["code"] & 127 else 0); took = (c["t1"] - c["t0"]) / 1e9
        V = sorted((w["t"], w["ino"], bytes.fromhex(w["d"])) for q in {x["fd1"], x["fd2"]} for w in wr[q] if t <= w["t"] <= c["t1"]); say = lambda n, res: (N[n].__setitem__(0, N[n][0] + 1), N[n].__setitem__(1, N[n][1] + (s.judge(c | {"res": res, "err": n[0] != "t" and True or c["err"]}, V, x, e["t"], code, took) is None)))
        i = c["res"].rfind("Command exited with code ")
        if c["err"] and i >= 0: say("failed call relabelled as timed out", c["res"][:i] + f"Command timed out after {c['timeout']} seconds")
        A, B = [b"".join(b for _, f, b in V if (f == x["fd1"]) == o).decode(errors="replace") for o in (True, False)]
        if A and B and len(A) + len(B) < 40000 and not c["err"]:
            q = [0] * len(A) + [1] * len(B); R.shuffle(q); I = [iter(A), iter(B)]; mixed = "".join(next(I[z]) for z in q)
            if mixed != c["res"]: say("two streams mixed inside their writes", mixed)
        if "\n\n[Showing lines " in c["res"]: n = "first line of a shortened result removed"; N[n][0] += 1; N[n][1] += s.judge(c | {"res": c["res"].split("\n", 1)[1]}, V, x, e["t"], code, took) is None
for n, (a, b) in N.items(): print(f"{n}: {b} of {a} noticed")
