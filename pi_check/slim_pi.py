"""Makes the kernel records of the Pi runs small enough to share: keeps what Pi itself started (start, arguments, end) and every write to those processes' output streams; drops what happened further down. Scores must not change; verify.sh checks that."""
import glob, gzip, json, os
for d in sorted(glob.glob("runs/pi_[uv]??")):
    m = json.load(open(d + "/meta.json")); f = d + "/kernel.jsonl.gz"; ev = [json.loads(l) for l in gzip.open(f, "rt")]; ev.sort(key=lambda e: e["t"])
    pi = next(e["pid"] for e in ev if e["k"] == "exec" and e["t"] >= m["start_boot"] and b"dist/bundle/cli.js" in bytes.fromhex(e["d"])); kids = {pi} | {e["pid"] for e in ev if e["k"] in ("fork", "exec") and e["ppid"] == pi}
    ino = {e[k] for e in ev if e["k"] == "exec" and e["pid"] in kids for k in ("fd1", "fd2")}
    keep = [e for e in ev if (e["pid"] in kids and e["k"] != "write" and e["k"] != "splice") or (e["k"] in ("write", "splice") and e["ino"] in ino)]
    with open(f + ".t", "wb") as raw, gzip.GzipFile("", "wb", 9, raw, mtime=0) as g: g.write("".join(json.dumps({k: v for k, v in e.items() if v or k in ("t", "k", "pid", "ppid", "ns", "len", "d", "fd1", "fd2", "total", "ino", "code")}, separators=(",", ":")) + "\n" for e in keep).encode())
    os.replace(f + ".t", f)
