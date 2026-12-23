"""Amendment 4: rates with intervals from runs/passN.calls.jsonl.  report.py PASS"""
import collections, json, math, os, random, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); R = f"{ROOT}/runs"; KIND = {t["id"][1:]: t["kind"] for t in json.load(open(f"{ROOT}/tasks2/tasks.json"))}
def cdf(k, n, p): return sum(math.comb(n, i) * p**i * (1 - p)**(n - i) for i in range(k + 1))
def cp(k, n):
    """Clopper-Pearson 95% interval"""
    def solve(f):
        a, b = 0.0, 1.0
        for _ in range(60): m = (a + b) / 2; a, b = (m, b) if f(m) else (a, m)
        return a
    return (0.0 if k == 0 else solve(lambda p: 1 - cdf(k - 1, n, p) < .025), 1.0 if k == n else solve(lambda p: cdf(k, n, p) > .025))
def boot(per):
    """per: (bad calls, calls) for each run; 95% interval of the rate per call, drawing whole runs"""
    g = random.Random(1); x = sorted((lambda s: sum(a for a, _ in s) / sum(b for _, b in s))(g.choices(per, k=len(per))) for _ in range(10000)); return x[249], x[9749]
pc = lambda x: f"{100 * x:.2f}%"
def table(d, rules):
    runs = collections.defaultdict(list)
    for r in d: runs[r["run"]].append(r)
    print(f"{len(runs)} runs, {len(d)} calls")
    for k in rules:
        per = [(sum(not r[k] for r in v), len(v)) for v in runs.values()]; bad = sum(a for a, _ in per); br = sum(a > 0 for a, _ in per); a, b = boot(per); e, f = cp(br, len(per))
        print(f"  {k:8} calls {bad:4} = {pc(bad / len(d))} [{pc(a)}, {pc(b)}]   runs {br:3} = {pc(br / len(per))} [{pc(e)}, {pc(f)}]")
if __name__ == "__main__":
    d = [json.loads(l) for l in open(f"{R}/pass{sys.argv[1]}.calls.jsonl")]; rules = ("command", "S", "M1", "M2"); print(open(f"{R}/pass{sys.argv[1]}.recorder.json").read()); print("ALL"); table(d, rules)
    for s, n in (("u", "large steps (u)"), ("v", "small steps (v)")): print(n); table([r for r in d if r["run"][0] == s], rules)
    for k in sorted(set(KIND.values())): print(k); table([r for r in d if KIND[r["run"][1:]] == k], rules)
    n = collections.Counter(r["run"] for r in d)
    for a, b in ((1, 15), (16, 30), (31, 99)): print(f"runs of {a} to {b} calls"); table([r for r in d if a <= n[r["run"]] <= b], rules)
    print("edits noticed (command rule and M2)")
    for e in ("line added before", "line added after", "last line removed", "all output removed", "one character added to the command"): v = [r["edits"][e] for r in d if e in r["edits"]]; print(f"  {e}: {sum(v)} of {len(v)}")
    print("calls that disagree under S, or on the command")
    for r in d:
        if not (r["S"] and r["command"]): print(" ", {k: r[k] for k in ("run", "call", "command", "M1", "M2", "shortened", "error", "starts", "bytes", "late_bytes", "root_exit", "spliced", "undecodable", "secs")})
