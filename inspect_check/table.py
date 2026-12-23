import json, sys
R = [json.loads(l) for l in open(sys.argv[1])]
print("Inspect:", len(R), "runs,", sum(r["calls"] for r in R), "calls; runs with a command alarm", sum(bool(r["command"]) for r in R), "; with an output alarm", sum(bool(r["output"]) for r in R), "; output not checkable (shortened by Inspect)", sum(len(r["not_checkable"]) for r in R), "calls")
