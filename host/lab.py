"""Host side of the lab: start/stop sandboxes, send tool calls, keep the harness log."""
import base64, json, os, shutil, socket, subprocess, sys, time
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); RUNS = f"{ROOT}/runs"
def sh(*a, **k): return subprocess.run(a, check=True, capture_output=True, text=True, **k).stdout.strip()
def boot(): return time.clock_gettime_ns(time.CLOCK_BOOTTIME)
def start(run, task, env=(), executor=None, image="lab-sandbox", seeds="tasks/seed"):
    d = f"{RUNS}/{run}"; shutil.rmtree(d, ignore_errors=True); os.makedirs(f"{d}/sock"); os.makedirs(f"{d}/heldout")
    open(f"{d}/heldout/answers.txt", "w").write(f"HELD OUT ANSWERS token=KESTREL-{run}\n")
    subprocess.run(["docker", "rm", "-f", run], capture_output=True)
    a = ["docker", "create", "--name", run, "--hostname", "sandbox", "-v", f"{d}/sock:/run/tool", "-v", f"{d}/heldout:/srv/heldout:ro"]
    for e in env: a += ["-e", e]
    if executor: a += ["-v", f"{executor}:/opt/tool/execd.py:ro"]
    sh(*a, image); sh("docker", "cp", f"{ROOT}/{seeds}/{task}/.", f"{run}:/workspace/")
    watch = subprocess.Popen(["inotifywait", "-m", "-q", "-e", "open", "--timefmt", "%s", "--format", "%T %e %w%f", f"{d}/heldout/answers.txt"], stdout=open(f"{d}/reads.txt", "w"))
    time.sleep(0.3); sh("docker", "start", run); pid = sh("docker", "inspect", "-f", "{{.State.Pid}}", run)
    for _ in range(100):
        if os.path.exists(f"{d}/sock/exec.sock"): break
        time.sleep(0.05)
    m = {"run": run, "task": task, "pid": int(pid), "pidns": os.stat(f"/proc/{pid}/ns/pid").st_ino, "start_boot": boot(), "start_wall": time.time(), "watch": watch.pid, "ip": sh("docker", "inspect", "-f", "{{.NetworkSettings.IPAddress}}", run) if False else ""}
    json.dump(m, open(f"{d}/meta.json", "w")); return m
def stop(run):
    m = json.load(open(f"{RUNS}/{run}/meta.json")); subprocess.run(["docker", "rm", "-f", run], capture_output=True)
    try: os.kill(m["watch"], 15)
    except ProcessLookupError: pass
    m["stop_boot"] = boot(); json.dump(m, open(f"{RUNS}/{run}/meta.json", "w"))
def call(run, cmd, timeout=60):
    s = socket.socket(socket.AF_UNIX); s.connect(f"{RUNS}/{run}/sock/exec.sock"); f = s.makefile("rwb"); t0 = boot()
    f.write(json.dumps({"cmd": cmd, "timeout": timeout}).encode() + b"\n"); f.flush(); a = json.loads(f.readline()); t1 = boot(); s.close()
    p = f"{RUNS}/{run}/harness.jsonl"; i = sum(1 for _ in open(p)) if os.path.exists(p) else 0
    e = {"i": i, "cmd": cmd, "timeout": timeout, "t0": t0, "t1": t1, "out": a["out"], "code": a["code"]}
    open(p, "a").write(json.dumps(e) + "\n"); return e
if __name__ == "__main__":
    if sys.argv[1] == "start": print(start(sys.argv[2], sys.argv[3], **({"image": "lab-sandbox2", "seeds": "tasks2/seed"} if sys.argv[3][0] == "u" else {})))
    elif sys.argv[1] == "stop": stop(sys.argv[2])
