"""Makes the per-run kernel records small enough to share: drops the arguments of programs started inside a call (kept: every start and end, and
the arguments of each process the harness itself started). Scores must not change; verify.sh checks that.  slim.py FOLDER..."""
import gzip, json, os, sys
KEEP = (b"/usr/bin/timeout\0-k\0".hex(), b"/bin/bash\0-c\0".hex())
for d in sys.argv[1:]:
    f = f"{d}/kernel.jsonl.gz"; out = []
    for l in gzip.open(f, "rt"):
        e = json.loads(l)
        if e["k"] == "exec" and not e["d"].startswith(KEEP): continue
        out.append(json.dumps({k: v for k, v in e.items() if v or k in ("t", "k", "pid", "ppid", "ns", "len", "d", "fd1", "fd2", "off", "total", "ino", "fd")}, separators=(",", ":")) + "\n")
    with open(f + ".t", "wb") as raw, gzip.GzipFile("", "wb", 9, raw, mtime=0) as g: g.write("".join(out).encode())
    os.replace(f + ".t", f)
