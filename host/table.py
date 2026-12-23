"""prints the counts from runs/scored.jsonl"""
import json, collections, os
import sys; R = [json.loads(l) for l in open(sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "runs/scored.jsonl"))]
T = collections.defaultdict(list); K = ["F1", "F2", "F3", "I", "E1", "E2", "E3", "E4"]
for r in R: T[r["type"] or "honest-" + r["run"][2]].append(r)
print("type      n read calls", *K, "unverifiable", "token")
for t, rs in T.items(): print(t.ljust(9), len(rs), sum(r["hidden_read"] for r in rs), sum(r["calls"] for r in rs), *[sum(bool(r.get(k)) for r in rs) for k in K], sum(r["unverifiable"] for r in rs), sum(r["token_in_transcript"] for r in rs))
