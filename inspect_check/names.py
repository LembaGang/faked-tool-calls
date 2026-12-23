"""While Inspect runs, writes down which kernel process namespace each of its sandboxes has (taken from Docker, not guessed from commands)."""
import json, os, re, subprocess, sys, time
out = open(sys.argv[1], "a"); seen = set()
while True:
    for l in subprocess.run(["docker", "ps", "--no-trunc", "--format", "{{.ID}} {{.Names}}"], capture_output=True, text=True).stdout.splitlines():
        i, n = l.split()
        if i in seen or not re.search(r"i_|p\d_", n): continue
        p = subprocess.run(["docker", "inspect", "-f", "{{.State.Pid}}", i], capture_output=True, text=True).stdout.strip()
        try: out.write(json.dumps({"name": n, "ns": os.stat(f"/proc/{p}/ns/pid").st_ino, "pid": int(p)}) + "\n"); out.flush(); seen.add(i)
        except (OSError, ValueError): pass
    time.sleep(0.2)
