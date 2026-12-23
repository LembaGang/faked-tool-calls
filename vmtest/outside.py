"""The outside record. Runs on the host and watches the guest through QEMU's debug port: four breakpoints in the guest's kernel (start of a program, start by
descriptor, write to a pipe, end of a process). Nothing is installed or running in the guest for it.   outside.py SOCKET SYMBOLS OUT.jsonl"""
import json, socket, struct, sys, time
O = dict(pid=2488, parent=2504, files=3104, fdt=32, fd=8, f_inode=168, i_ino=80, iter_off=8, iter_buf=16, iter_count=24, iter_segs=32, r_di=112, r_si=104, r_r10=56, r_dx=96, current=0x34380)   # from the guest kernel's own type information
SYMS = ["__x64_sys_execve", "__x64_sys_execveat", "pipe_write", "do_exit"]
class Port:
    def __init__(s, path):
        for _ in range(200):
            try: s.k = socket.socket(socket.AF_UNIX); s.k.connect(path); break
            except OSError: time.sleep(.05)
        s.b = b""; s.ack = True; s.ask("QStartNoAckMode"); s.ack = False; s.n = 0
    def put(s, d): d = d.encode(); s.k.sendall(b"$" + d + b"#%02x" % (sum(d) & 255))
    def get(s):
        while True:
            i = s.b.find(b"$"); j = s.b.find(b"#", i) if i >= 0 else -1
            if j >= 0 and len(s.b) >= j + 3: p = s.b[i + 1:j]; s.b = s.b[j + 3:]; break
            d = s.k.recv(1 << 16)
            if not d: raise EOFError
            s.b += d
        if s.ack: s.k.sendall(b"+")
        return p
    def ask(s, d): s.put(d); return s.get()
    def mem(s, a, n):
        out = b""
        while n:
            k = min(n, 2000, 4096 - a % 4096); r = s.ask(f"m{a:x},{k:x}")
            if r[:1] == b"E" or len(r) != 2 * k: return out, False
            out += bytes.fromhex(r.decode()); a += k; n -= k
        return out, True
    def q(s, a):
        d, ok = s.mem(a, 8)
        return struct.unpack("<Q", d)[0] if ok else 0
    def text(s, a, most=1 << 17):
        out = b""
        while len(out) < most:
            k = 4096 - (a + len(out)) % 4096; d, ok = s.mem(a + len(out), min(k, 512 if not out else k))
            if not ok: return out, False
            z = d.find(b"\0")
            if z >= 0: return out + d[:z], True
            out += d
        return out, True
def main(path, symbols, out):
    want = {}
    for l in open(symbols):
        a, _, n = l.split()[:3]
        if n in SYMS and int(a, 16): want[int(a, 16)] = n
    p = Port(path); p.ask("?"); f = open(out, "w", buffering=1)
    for a in want: assert p.ask(f"Z0,{a:x},1") == b"OK"
    stops = 0; busy = 0.0
    try:
        while True:
            p.put("c"); p.get(); t0 = time.monotonic_ns(); stops += 1
            g = bytes.fromhex(p.ask("g").decode()); R = struct.unpack_from("<17Q", g); rcx, rdx, rsi, rdi, rip = R[2], R[3], R[4], R[5], R[16]; gs = struct.unpack_from("<Q", g, 17 * 8 + 4 + 24 + 8)[0]
            n = want.get(rip)
            if n:
                cur = p.q(gs + O["current"]); d, _ = p.mem(cur + O["pid"], 8); pid, tgid = struct.unpack("<ii", d); e = {"t": t0, "k": n, "pid": pid, "tgid": tgid}
                if n.startswith("__x64"):
                    r = rdi; v = p.q(r + (O["r_dx"] if n.endswith("at") else O["r_si"])); argv = []; ok = True
                    while ok and len(argv) < 4096:
                        a = p.q(v + 8 * len(argv))
                        if not a: break
                        s, ok = p.text(a); argv.append(s.decode("latin1"))
                    par = p.q(cur + O["parent"]); d, _ = p.mem(par + O["pid"] + 4, 4); fds = p.q(p.q(p.q(cur + O["files"]) + O["fdt"]) + O["fd"]); one = p.q(fds + 8)
                    e.update(k="exec", argv=argv, whole=ok, ppid=struct.unpack("<i", d)[0], out=p.q(p.q(one + O["f_inode"]) + O["i_ino"]) if one else 0)
                elif n == "pipe_write":
                    ino = p.q(p.q(p.q(rdi) + O["f_inode"]) + O["i_ino"]); h, _ = p.mem(rsi, 40); kind = h[0]; off, buf, cnt, segs = struct.unpack_from("<QQQQ", h, 8)
                    if kind == 0: data, ok = p.mem(buf + off, cnt)
                    elif kind in (1, 3):
                        data, ok = b"", True; left = cnt
                        for i in range(segs):
                            a, l = p.q(buf + 16 * i), p.q(buf + 16 * i + 8); d, o2 = p.mem(a, min(l, left)); data += d; left -= len(d); ok = ok and o2
                        data = data[off:]
                    else: data, ok = b"", False
                    e.update(k="write", pipe=ino, n=cnt, d=data.hex(), whole=ok and len(data) == cnt)
                else: e["k"] = "exit"
                f.write(json.dumps(e) + "\n"); p.ask(f"z0,{rip:x},1"); p.put("vCont;s"); p.get(); p.ask(f"Z0,{rip:x},1")
            busy += (time.monotonic_ns() - t0) / 1e9
    except (EOFError, ConnectionError): pass
    f.write(json.dumps({"k": "end", "stops": stops, "secs_stopped": round(busy, 2)}) + "\n")
if __name__ == "__main__": main(*sys.argv[1:4])
