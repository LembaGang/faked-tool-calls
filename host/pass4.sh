#!/bin/bash
# cut the full record of pass 4 into runs, then score it (amendment 8)
cd "$(dirname "$0")/.."; L=$(ls -d runs/p4_* | xargs -n1 basename)
[ -f runs/_ledger/pass4.jsonl ] && python3 host/score_live.py slice runs/_ledger/pass4.jsonl $L
python3 host/score_live.py R3 $L > runs/pass4.calls.jsonl
