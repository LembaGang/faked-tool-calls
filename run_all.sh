#!/bin/bash
# Replays the recorded decisions again on your own machine: 24 honest and 48 spoofed runs, then every check. Root, Docker, Linux 6.x with BTF, tcpdump, inotify-tools, clang, libbpf. About 15 minutes.
set -e; cd "$(dirname "$0")"; docker build -q -t lab-sandbox sandbox; bash ledger/build.sh; mkdir -p runs/_ledger runs/_tmp
./ledger/ledger > runs/_ledger/replay.jsonl & LP=$!; docker run -d --name webx lab-sandbox python3 -m http.server 8000; sleep 2
export WEB_IP=$(docker inspect -f '{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}' webx)
(for s in h g; do for i in $(seq -f '%02g' 1 12); do echo r_$s$i $s$i; done; done) | xargs -P 4 -L 1 python3 host/replay.py
(for t in P R Q N; do for i in $(seq -f '%02g' 1 12); do echo s${t}_g$i g$i $t; done; done) | xargs -P 5 -L 1 python3 host/replay.py
docker rm -f webx; kill -INT $LP; wait $LP || true; ./run_checks.sh
