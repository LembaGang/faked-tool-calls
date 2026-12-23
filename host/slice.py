"""Splits the kernel record into one gzip file per run (runs/NAME/kernel.jsonl.gz), so that the checks can be rerun without the full record.  slice.py LEDGER RUN..."""
import gzip, json, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from check import RUNS, ledger
ms = [json.load(open(f"{RUNS}/{n}/meta.json")) for n in sys.argv[2:]]
for n, ev in ledger(sys.argv[1], ms).items():
    with gzip.GzipFile(f"{RUNS}/{n}/kernel.jsonl.gz", "wb", mtime=0) as f: f.write("".join(json.dumps(e, separators=(",", ":")) + "\n" for e in ev).encode())
