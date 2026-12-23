"""pass_.py plan | honest | fakes | plain   (output under $VMDIR/runs)"""
import json, os, random, sys, time
from concurrent.futures import ThreadPoolExecutor
H = os.path.dirname(os.path.abspath(__file__)); L = os.path.dirname(H); sys.path[:0] = [H, L + "/inspect_check"]; import guest, task2
OUT = guest.V + "/runs"
def secs(r):
    t = 0
    for l in open(f"{L}/runs/{r}/harness.jsonl"):
        try: e = json.loads(l)
        except ValueError: continue
        t += (e["t1"] - e["t0"]) / 1e9
    return t
S = {f"{s}{i:02d}": secs(f"{s}{i:02d}") for s in "uv" for i in range(1, 41)}; R = random.Random(20261223)
honest = sorted(r for r in S if S[r] <= 45); R.shuffle(honest); short = sorted((r for r in honest if len(task2.commands(r)) >= 8), key=S.get)[:12]
fakes = {r: dict(zip(R.sample(range(len(task2.commands(r))), 4), ["invented", "invented", "other", "other"])) for r in short}
def go(kind):
    end = time.time() + 5400; runs = {"honest": honest, "fakes": short, "plain": honest[:10]}[kind]
    def one(r):
        if time.time() > end: return print(r, "not started", flush=True)
        if os.path.exists(f"{OUT}/{kind}/{r}/done"): return print(kind, r, "done before", flush=True)
        t = time.time()
        try: guest.play(r, f"{OUT}/{kind}/{r}", task2.commands(r), watch=kind != "plain", fakes=fakes[r] if kind == "fakes" else {}); open(f"{OUT}/{kind}/{r}/done", "w").close(); print(kind, r, "done", round(time.time() - t), flush=True)
        except Exception as e: print(kind, r, "FAILED", repr(e), flush=True)
    with ThreadPoolExecutor(4) as x: list(x.map(one, runs))
if __name__ == "__main__":
    if sys.argv[1] == "plan": print(len(honest), sum(len(task2.commands(r)) for r in honest), honest); print(fakes); print(sum(S[r] for r in honest))
    else: go(sys.argv[1])
