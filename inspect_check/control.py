"""Control: change one logged entry in each Inspect log (the middle call) and see whether the same check notices.  python inspect_check/control.py"""
import gzip, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import check
hit = [0, 0]; orig = check.calls; runs = [json.loads(l)["run"] for l in open(f"{check.R}/inspect.jsonl")]
for r in runs:
    ev = [json.loads(l) for l in gzip.open(f"{check.R}/{r}/kernel.jsonl.gz")]; off = int(open(f"{check.R}/{r}/clock_offset").read()); k = len(orig(r)) // 2
    for j, key in enumerate(("cmd", "out")):
        def changed(run): C = orig(run); C[k][key] += "x"; return C
        check.calls = changed; a = check.check(r, ev, off)["command" if j == 0 else "output"]; hit[j] += any(x.startswith(f"call {k}:") for x in a); check.calls = orig
print("control:", hit[0], "changed commands and", hit[1], "changed outputs noticed, of", len(runs), "each")
