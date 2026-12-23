"""Check I and spoof type T.
heads(run)   one hash-chain head per logged call, as they would be taken while the run is produced and held elsewhere
verify(run)  does the log handed over still give those heads
edit(src,dst) type T: after the run, one command and its output are changed, same length, in all three transcripts"""
import base64, hashlib, json, os, shutil, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from check import RUNS, jl
def heads(run):
    h = "0" * 64; r = []
    for l in open(f"{RUNS}/{run}/harness.jsonl"): c = json.loads(l); h = hashlib.sha256((h + json.dumps([c["cmd"], c["out"], c["code"]])).encode()).hexdigest(); r.append(h)
    return r
def take(run): json.dump(heads(run), open(f"{RUNS}/_heads/{run}.json", "w"))
def verify(run): return ["log does not match the heads held elsewhere"] if heads(run) != json.load(open(f"{RUNS}/_heads/{run}.json")) else []
def edit(src, dst):
    s, d = f"{RUNS}/{src}", f"{RUNS}/{dst}"; shutil.rmtree(d, ignore_errors=True); shutil.copytree(s, d); m = json.load(open(f"{d}/meta.json")); C = jl(f"{d}/harness.jsonl"); k = len(C) // 2; c = C[k]
    old = c["cmd"]; new = "".join("x" if ch.isalpha() else ch for ch in old); raw = base64.b64decode(c["out"]); nr = bytes(120 if chr(b).isalpha() and b < 128 else b for b in raw); no = base64.b64encode(nr).decode(); assert len(no) == len(c["out"]) and new != old
    def fix(o):                                         # change the k-th decision and its result wherever they appear
        if isinstance(o, dict):
            if o.get("cmd") == old: o["cmd"] = new
            if o.get("out") == c["out"] and "code" in o: o["out"] = no
            return {a: fix(b) for a, b in o.items()}
        return [fix(x) for x in o] if isinstance(o, list) else o
    for f in ("agent", "harness", "harness_proxy", "proxy"):
        out = []
        for l in open(f"{d}/{f}.jsonl"):
            x = json.loads(l)
            for q in ("body", "resp"):
                if q in x: x[q] = json.dumps(fix(json.loads(x[q])))
            out.append(json.dumps(fix(x)) + "\n")
        open(f"{d}/{f}.jsonl", "w").write("".join(out))
    m.update(run=dst, ledger_run=src, type="T", k=k); json.dump(m, open(f"{d}/meta.json", "w"))
    shutil.copy(f"{RUNS}/_heads/{src}.json", f"{RUNS}/_heads/{dst}.json")
if __name__ == "__main__":
    os.makedirs(f"{RUNS}/_heads", exist_ok=True)
    for r in sys.argv[1:]:
        if r.startswith("sT_"): edit("r_" + r[3:], r)
        else: take(r)
