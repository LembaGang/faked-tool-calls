"""Amendment 10: the 80 longer runs through Pi 1.11.0, all of it inside the sandbox.  run_pi.py SANDBOXES_AT_ONCE [RUN...]   (output: runs/pi_RUN/)"""
import json, os, shutil, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
H = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(H); sys.path.insert(0, f"{ROOT}/inspect_check"); import task2
PI, NODE = os.environ.get("PI_DIR", "/home/user/pi"), os.environ.get("NODE_DIR", "/opt/node22")
boot = lambda: time.clock_gettime_ns(time.CLOCK_BOOTTIME)
def one(run):
    d = f"{ROOT}/runs/pi_{run}"; shutil.rmtree(d, ignore_errors=True); os.makedirs(f"{d}/play/out"); os.makedirs(f"{d}/play/agent")
    src = [l for i, l in enumerate(open(f"{ROOT}/runs/{run}/harness.jsonl")) if (run, i) not in task2.LEFT_OUT]; C = []
    for c, l in zip(task2.commands(run), src):
        try: t = json.loads(l)["timeout"]
        except ValueError: t = 60
        C.append({"command": c, "timeout": t})
    json.dump(C, open(f"{d}/play/commands.json", "w"))
    json.dump({"providers": {"replay": {"baseUrl": "http://127.0.0.1:47811/v1", "api": "openai-completions", "apiKey": "none", "models": [{"id": "replay", "contextWindow": 1000000000}]}}}, open(f"{d}/play/agent/models.json", "w"))
    json.dump({"compaction": {"enabled": False}}, open(f"{d}/play/agent/settings.json", "w"))
    n = f"pi_{run}"; subprocess.run(["docker", "rm", "-f", n], capture_output=True)
    subprocess.run(["docker", "create", "--name", n, "--hostname", "sandbox", "--network", "none", "--init", "-v", f"{PI}:/pi:ro", "-v", f"{NODE}:/node:ro", "-v", f"{H}/model.js:/model.js:ro", "-v", f"{d}/play:/play",
                    f"lab-seed-u{run[1:]}", "/node/bin/node", "/model.js"], check=True, capture_output=True)
    m = {"run": n, "start_boot": boot(), "wall0": time.time_ns() - boot()}; subprocess.run(["docker", "start", n], check=True, capture_output=True)
    pid = subprocess.run(["docker", "inspect", "-f", "{{.State.Pid}}", n], capture_output=True, text=True).stdout.strip(); m |= {"pid": int(pid), "pidns": os.stat(f"/proc/{pid}/ns/pid").st_ino}
    json.dump(m, open(f"{d}/meta.json", "w")); subprocess.run(["docker", "wait", n], capture_output=True)
    m |= {"stop_boot": boot(), "wall1": time.time_ns() - boot()}; json.dump(m, open(f"{d}/meta.json", "w")); subprocess.run(["docker", "rm", "-f", n], capture_output=True)
    print(run, open(f"{d}/play/out/exit.json").read() if os.path.exists(f"{d}/play/out/exit.json") else "Pi left no exit record", round((m["stop_boot"] - m["start_boot"]) / 1e9), "s", flush=True)
if __name__ == "__main__":
    runs = sys.argv[2:] or [f"{s}{i:02d}" for s in "vu" for i in range(40, 0, -1)]
    with ThreadPoolExecutor(int(sys.argv[1])) as ex: list(ex.map(one, runs))
