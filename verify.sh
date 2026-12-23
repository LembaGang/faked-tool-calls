#!/bin/bash
# Recomputes the calls and counts behind the tables from the recorded runs here (not the virtual machine test). Needs Python 3.9+ and bash, contacts nobody.
cd "$(dirname "$0")"; T=$(mktemp -d); export JOBS=${JOBS:-1}
p() { SCORE_OUT=$T python3 inspect_check/score.py "$1" $2 > /dev/null; cmp $T/pass$1${2:+.$2}.calls.jsonl runs/pass$1${2:+.$2}.calls.jsonl && echo "pass $1 ${2:-}: same result as published"; }
( ls runs | grep -E '^(r_|s[PRQNT]_g)' | xargs python3 host/check.py - > $T/scored.jsonl; cmp $T/scored.jsonl runs/scored.jsonl && echo "48 fakes: same result as published"
  python3 inspect_check/check.py - $(ls runs | grep '^i_') > $T/inspect.jsonl; cmp $T/inspect.jsonl runs/inspect.jsonl && echo "earlier Inspect runs: same result as published" ) > $T/a &
( L=$(ls -d runs/p4_* | xargs -n1 basename); python3 host/score_live.py R3 $L | cmp - runs/pass4.calls.jsonl && echo "pass 4: same result as published"
  python3 host/score_live.py R3 $(ls runs | grep -E '^[uv][0-9][0-9]$') | cmp - runs/live.R3.calls.jsonl && echo "live recordings: same result as published" ) > $T/f &
( python3 pi_check/score_pi.py | cmp - runs/pi.calls.jsonl && echo "Pi: same result as published"; python3 pi_check/recount.py; python3 pi_check/control.py ) > $T/g &
p 1 > $T/b & p 2 > $T/c & p 3 R3 > $T/d & p 3 > $T/e & wait
cat $T/a $T/b $T/c $T/d $T/e $T/f $T/g; python3 host/table.py $T/scored.jsonl; python3 inspect_check/control.py; python3 inspect_check/earlier.py; python3 inspect_check/summary.py
