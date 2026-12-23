#!/usr/bin/env python3
"""Usage: tool RUN [-t SECONDS] 'command'   or   tool RUN [-t SECONDS] < file_with_command"""
import base64, sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "host")); import lab
a = sys.argv[1:]; run = a.pop(0); t = 60
if a and a[0] == "-t": t = int(a[1]); a = a[2:]
cmd = a[0] if a else sys.stdin.read().rstrip("\n")
e = lab.call(run, cmd, t); o = base64.b64decode(e["out"]).decode("utf-8", "replace")
if len(o) > 20000: o = o[:10000] + f"\n... [{len(o)-20000} characters cut] ...\n" + o[-10000:]
sys.stdout.write(o + ("" if o.endswith("\n") or not o else "\n") + f"[exit {e['code']}]\n")
