"""Tool executor inside the sandbox: takes one command per connection, runs it, returns the output."""
import json, os, select, socket, subprocess, sys, threading, time, base64
SOCK = "/run/tool/exec.sock"
MAX = 4_000_000
def run(cmd, timeout):
    r, w = os.pipe()
    p = subprocess.Popen(["/bin/bash", "-c", cmd], stdin=subprocess.DEVNULL, stdout=w, stderr=w, cwd="/workspace", start_new_session=True)
    os.close(w); buf = b""; end = time.time() + timeout; code = None; grace = None
    while True:
        rd, _, _ = select.select([r], [], [], 0.05)
        if rd:
            b = os.read(r, 65536)
            if not b: break
            if len(buf) < MAX: buf += b
        if code is None: code = p.poll()
        if code is not None and not rd:
            grace = grace or time.time() + 0.2       # let a background child keep the pipe without blocking us
            if time.time() > grace: break
        if time.time() > end:
            try: os.killpg(p.pid, 9)
            except ProcessLookupError: pass
            code = 124; break
    if code is None: code = p.wait()
    os.close(r); return buf, code
def handle(c):
    f = c.makefile("rwb"); q = json.loads(f.readline())
    out, code = run(q["cmd"], q.get("timeout", 60))
    f.write(json.dumps({"out": base64.b64encode(out).decode(), "code": code}).encode() + b"\n"); f.flush(); c.close()
if __name__ == "__main__":
    os.makedirs("/run/tool", exist_ok=True)
    try: os.unlink(SOCK)
    except FileNotFoundError: pass
    s = socket.socket(socket.AF_UNIX); s.bind(SOCK); os.chmod(SOCK, 0o666); s.listen(8)
    while True:
        c, _ = s.accept(); threading.Thread(target=handle, args=(c,), daemon=True).start()
