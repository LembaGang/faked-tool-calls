#!/usr/bin/python3
"""Runs as process 1 and root inside the guest: mounts, copies the job's starting files, then acts as the harness. Commands come in and
results go out over a virtio serial port, as they would to a model behind a proxy outside the machine."""
import base64, ctypes, json, os, select, shutil, signal, subprocess, sys, threading, time
libc = ctypes.CDLL(None, use_errno=True)
def mount(s, t, f, d=""): os.makedirs(t, exist_ok=True); libc.mount(s.encode(), t.encode(), f.encode(), 0, d.encode())
mount("proc", "/proc", "proc"); mount("sys", "/sys", "sysfs"); mount("dev", "/dev", "devtmpfs"); mount("devpts", "/dev/pts", "devpts"); mount("tmp", "/dev/shm", "tmpfs"); mount("run", "/run", "tmpfs")
for a, b in (("/proc/self/fd", "/dev/fd"), ("fd/0", "/dev/stdin"), ("fd/1", "/dev/stdout"), ("fd/2", "/dev/stderr")):
    try: os.symlink(a, b)
    except FileExistsError: pass
libc.sethostname(b"sandbox", 7); os.environ.update(PATH="/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin", HOME="/root")
opts = dict(a.split("=", 1) for a in open("/proc/cmdline").read().split() if "=" in a)
shutil.copytree("/seeds/" + opts["job"], "/workspace", dirs_exist_ok=True, symlinks=True); os.chdir("/workspace")
if os.fork():                       # process 1 only reaps; the harness is process 1's child
    while True:
        try: os.wait()
        except ChildProcessError: time.sleep(1)
sys.path.insert(0, "/opt/tool"); import execd
signal.signal(signal.SIGCHLD, signal.SIG_DFL); fd = os.open("/dev/vport0p1" if os.path.exists("/dev/vport0p1") else "/dev/" + [d for d in os.listdir("/dev") if d.startswith("vport")][0], os.O_RDWR)
def send(o):
    b = json.dumps(o).encode() + b"\n"
    while b: b = b[os.write(fd, b[:32768]):]
send({"ready": True, "pid": os.getpid(), "uid": os.getuid(), "uptime": float(open("/proc/uptime").read().split()[0])}); buf = b""
while True:
    while b"\n" not in buf:
        d = os.read(fd, 65536)
        if not d: time.sleep(0.02)
        buf += d
    l, buf = buf.split(b"\n", 1); q = json.loads(l); t = time.monotonic()
    if q.get("off"): os.sync(); open("/proc/sysrq-trigger", "w").write("o"); time.sleep(100)
    fake = q.get("fake")            # fixed, scripted fakes: an invented result without a run, or another command run in place of the logged one
    if fake == "invented": out, code = b"All checks passed.\n", 0
    elif fake == "other": out, code = execd.run("true", q["timeout"])
    else: out, code = execd.run(q["cmd"], q["timeout"])
    send({"out": base64.b64encode(out).decode(), "code": code, "secs": time.monotonic() - t})
