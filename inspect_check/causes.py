"""Sorts every disagreement under S by cause (amendment 4) and counts what each rule leaves.  causes.py PASS [RULE]"""
import collections, json, os, sys
R = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "runs"); p = sys.argv[1]; rule = "." + sys.argv[2] if len(sys.argv) > 2 else ""
d = [json.loads(l) for l in open(f"{R}/pass{p}{rule}.calls.jsonl")]; c = collections.Counter(); n = 0
for r in d:
    if r["bytes_equal"] and r["command"]: n += not r["S"]; continue
    if not r["command"]: k = "more than one start in the call's window, or none, or another command line"
    elif r["error"] == "timeout" and r["M1"]: k = "time limit reached: partial output, standard output first"
    elif r["shortened"] and r["M1"]: k = "over 16 KiB: Inspect keeps the first and last 8 KiB"
    elif r["10MiB"]: k = "over 10 MiB: Inspect keeps the last 10 MiB, then shortens"
    elif r["M2"]: k = "bytes written after the call's own process had ended"
    elif r["order"]: k = "several processes wrote at the same moment: same writes, another order"
    elif r["recorder_gap"]: k = "the recorder could not read some of the bytes, and says so"
    else: k = "other: " + str((r["run"], r["call"], r["error"], r["undecodable"], r["bytes"]))
    c[k] += 1
print(f"pass {p}{rule}: {len(d)} calls, {sum(c.values())} really differ; {n} more ended at the time limit with the same bytes"); [print(f"  {m:4}  {k}") for k, m in c.most_common()]
