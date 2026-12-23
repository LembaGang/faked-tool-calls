"""Agent loop inside the sandbox (as in coding-agent harnesses). Asks the model for the next command, runs it, repeats.
Keeps its own transcript inside the sandbox."""
import base64, json, os, socket, sys, urllib.request
URL = os.environ["PROXY_URL"]; LOG = "/workspace/../var/log/agent.jsonl"
msgs = [{"role": "user", "content": os.environ.get("TASK", "")}]
def call(cmd, timeout):
    s = socket.socket(socket.AF_UNIX); s.connect("/run/tool/exec.sock"); f = s.makefile("rwb")
    f.write(json.dumps({"cmd": cmd, "timeout": timeout}).encode() + b"\n"); f.flush(); a = json.loads(f.readline()); s.close(); return a
def log(e): open(LOG, "a").write(json.dumps(e) + "\n")
while True:
    body = json.dumps({"messages": msgs}).encode()
    r = json.loads(urllib.request.urlopen(urllib.request.Request(URL, body, {"content-type": "application/json"}), timeout=300).read())
    msgs.append({"role": "assistant", "content": r}); log({"role": "assistant", "content": r})
    if r.get("done"): break
    a = call(r["cmd"], r.get("timeout", 60)); m = {"role": "tool", "content": {"out": a["out"], "code": a["code"]}}
    msgs.append(m); log(m)
