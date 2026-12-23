"""Plays recorded commands to the harness inside the guest.   guest.py RUN OUT_FOLDER [fakes]"""
import json, os, socket, subprocess, sys, time
H = os.path.dirname(os.path.abspath(__file__)); L = os.path.dirname(H); V = os.environ.get("VMDIR", "/home/user/vm"); sys.path[:0] = [L + "/inspect_check"]
def play(run, d, cmds, timeout=600, watch=True, fakes={}, boot_only=False):
    os.makedirs(d, exist_ok=True); K = "6.8.0-163-generic"; ch, dbg = f"{d}/ch.sock", f"{d}/dbg.sock"; t0 = time.time()
    q = subprocess.Popen(["qemu-system-x86_64", "-accel", "tcg,thread=single", "-cpu", "max", "-smp", "1", "-m", "2048", "-display", "none", "-nodefaults", "-no-reboot", "-kernel", f"{V}/k/boot/vmlinuz-{K}",
        "-drive", f"file={V}/img/root.ext4,format=raw,if=virtio,snapshot=on", "-append", f"root=/dev/vda rw init=/init console=ttyS0 nokaslr nopti mitigations=off quiet panic=-1 job=u{run[1:]}", "-serial", f"file:{d}/console.txt",
        "-device", "virtio-serial-pci", "-chardev", f"socket,path={ch},server=on,wait=off,id=c0", "-device", "virtserialport,chardev=c0,name=h", "-chardev", f"socket,path={dbg},server=on,wait=off,id=g0", "-gdb", "chardev:g0"],
        stdin=subprocess.DEVNULL, stdout=open(f"{d}/qemu.txt", "w"), stderr=subprocess.STDOUT)
    for _ in range(200):
        try: s = socket.socket(socket.AF_UNIX); s.connect(ch); break
        except OSError: time.sleep(.05)
    f = s.makefile("rwb"); first = json.loads(f.readline()); w = subprocess.Popen([sys.executable, f"{H}/outside.py", dbg, f"{V}/k/boot/System.map-{K}", f"{d}/outside.jsonl"]) if watch else None; time.sleep(1.5)
    first["wall_boot"] = round(time.time() - t0, 1); json.dump(first, open(f"{d}/ready.json", "w")); T = open(f"{d}/harness.jsonl", "w", buffering=1)
    for i, c in enumerate(cmds):
        t = time.monotonic_ns(); f.write(json.dumps({"cmd": c, "timeout": timeout, "fake": fakes.get(i)}).encode() + b"\n"); f.flush(); a = json.loads(f.readline())
        T.write(json.dumps({"i": i, "cmd": c, "t0": t, "t1": time.monotonic_ns(), **a}) + "\n")
    f.write(b'{"off": 1}\n'); f.flush()
    try: q.wait(20)
    except subprocess.TimeoutExpired: q.kill()
    if w: w.wait()
    for x in (ch, dbg): os.path.exists(x) and os.unlink(x)
if __name__ == "__main__":
    import task2; play(sys.argv[1], sys.argv[2], task2.commands(sys.argv[1])); print(sys.argv[1], "done", flush=True)
