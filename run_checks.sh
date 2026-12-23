#!/bin/bash
# after new runs: takes the hash-chain heads, makes the 12 edited copies (type T), slices the kernel record, runs every check
cd "$(dirname "$0")"; L=${1:-runs/_ledger/replay.jsonl}
N=$(cd runs; ls -d r_* s[PRQN]_g*); python3 host/integrity.py $N $(for i in $(seq -f '%02g' 1 12); do echo sT_g$i; done)
python3 host/slice.py $L $N; python3 host/check.py - $(cd runs; ls | grep -E '^(r_|s[PRQNT]_g)') > runs/scored.jsonl; python3 host/table.py
