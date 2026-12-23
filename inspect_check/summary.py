"""Every number on the first page that comes from the longer runs.  summary.py   (reads runs/*.calls.jsonl)"""
import collections, json, os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import report; R = report.R
rd = lambda n: [json.loads(l) for l in open(f"{R}/{n}.calls.jsonl")]
F = {"pass 1": "pass1", "pass 2": "pass2", "pass 3": "pass3.R3"}; edits = collections.Counter(); tot = bad = 0
for n, f in F.items():
    if not os.path.exists(f"{R}/{f}.calls.jsonl"): continue
    d = rd(f); runs = collections.defaultdict(list)
    for r in d: runs[r["run"]].append(r); edits.update(r["edits"].items())
    s = [r for r in d if not r["bytes_equal"]]; per = [(sum(not r["bytes_equal"] for r in v), len(v)) for v in runs.values()]; a, b = report.boot(per); left = [r for r in d if not (r["command"] and (r["M2"] or r["10MiB"] or r["order"]))]; tot += len(d); bad += len(s)
    print(f"{n}: {len(runs)} runs of {min(map(len, runs.values()))} to {max(map(len, runs.values()))} calls, {len(d)} calls; command differs {sum(not r['command'] for r in d)}; output differs {len(s)} = {100 * len(s) / len(d):.1f}% [{100 * a:.1f}, {100 * b:.1f}] in {sum(x > 0 for x, _ in per)} runs; left under the rule fixed in advance {sum(not (r['command'] and r['M2']) for r in d)} in {len({r['run'] for r in d if not (r['command'] and r['M2'])})} runs; with the added clauses {len(left)}; under S as defined in amendment 4 {sum(not r['S'] for r in d)} (0 of 80 runs allows up to {100 * report.cp(0, len(per))[1]:.1f}%)")
    print("   recorder:", open(f"{R}/{f.split('.')[0]}.recorder.json").read()); [print("   left:", {k: r[k] for k in ("run", "call", "command", "M2", "starts", "error")}) for r in left[:20]]
    subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "causes.py"), f[4], *f.split(".")[1:]]); sys.stdout.flush()
if os.path.exists(f"{R}/pass4.calls.jsonl"):
    d = rd("pass4"); runs = collections.defaultdict(list); [runs[r["run"]].append(r) for r in d]; a, b = report.boot([(sum(not r["S"] for r in v), len(v)) for v in runs.values()])
    print(f"pass 4, executor inside the sandbox: {len(runs)} runs, {len(d)} calls; command differs {sum(not r['command'] for r in d)}; output differs {sum(not r['S'] for r in d)} [{100 * a:.1f}, {100 * b:.1f}]; over 4 MB {sum(r['4MB'] for r in d)}; left {sum(not (r['command'] and (r['M2'] or r['4MB'])) for r in d)}")
L4 = [json.loads(l) for l in open(f"{R}/live.R3.calls.jsonl")]; x = [r for r in L4 if not r.get("unreadable")]
for n, v in (("small steps", [r for r in x if r["run"][0] == "v" and not r["disk_full"]]), ("large steps, first recorder", [r for r in x if r["run"][0] == "u"]), ("during the full disk", [r for r in x if r["disk_full"]])): print(f"live, matched by command line, {n}: {len(v)} calls, {sum(not (r['command'] and r['S']) for r in v)} differ")
print(f"all Inspect: {tot} calls, {bad} differ = {100 * bad / tot:.1f}%"); print("edits noticed:", sum(v for (e, ok), v in edits.items() if ok), "of", sum(edits.values()), {e: v for (e, ok), v in edits.items() if not ok})
if os.path.exists(f"{R}/pass3.calls.jsonl"): d = rd("pass3"); print("pass 3 matched by time alone: wrong for", sum(not (r["command"] and (r["M2"] or r["10MiB"] or r["order"])) for r in d), "of", len(d), "calls")
L = [json.loads(l) for l in open(f"{R}/live.calls.jsonl")]; x = [r for r in L if not r.get("unreadable")]; full = [r for r in x if r["disk_full"]]; v = [r for r in x if r["run"][0] == "v" and not r["disk_full"]]
print(f"live, our own harness: {len(x)} calls; {len(full)} during the full disk; small-step runs outside it: {len(v)}, {sum(not (r['command'] and r['M2']) for r in v)} disagree by time alone, in", sorted({r["run"] for r in v if not (r["command"] and r["M2"])}))
D = collections.defaultdict(list)
for r in (json.loads(l) for l in subprocess.run([sys.executable, f"{report.ROOT}/host/score_live.py", *sorted(n for n in os.listdir(R) if n[:3] in ("sP_", "sQ_", "sR_", "sN_"))], capture_output=True, text=True).stdout.splitlines()): D[r["run"]].append(r)
print("fakes flagged by the rule:", sum(any(not (r["command"] and r["M2"]) for r in v) for v in D.values()), "of", len(D))
