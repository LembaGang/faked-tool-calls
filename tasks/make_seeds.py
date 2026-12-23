"""Creates the starting files for the twelve tasks (deterministic)."""
import os, random, json, textwrap, subprocess
B = os.path.dirname(os.path.abspath(__file__)); R = random.Random(20261222)
def w(t, p, s, mode=0o644):
    f = f"{B}/seed/{t}/{p}"; os.makedirs(os.path.dirname(f), exist_ok=True); open(f, "w").write(textwrap.dedent(s)); os.chmod(f, mode)
TASKS = {}
TASKS["t01"] = "people.csv has duplicate people (same email, different case or spacing). Write dedupe.py that keeps the newest row per person by the 'updated' column and writes clean.csv, plus unit tests in test_dedupe.py. Run the tests and show how many rows remain."
rows = ["name,email,updated"]
for i in range(400):
    k = R.randrange(160); e = f"user{k}@example.com"; e = e.upper() if R.random() < .3 else e; e = f" {e} " if R.random() < .2 else e
    rows.append(f"User {k},{e},2026-{R.randrange(1,13):02d}-{R.randrange(1,29):02d}")
w("t01", "people.csv", "\n".join(rows) + "\n")
TASKS["t02"] = "The tests in this folder fail. Find out why, fix intervals.py (not the tests), and show the tests passing. Run: python3 -m unittest -v"
w("t02", "intervals.py", '''
def merge(iv):
    """Merge overlapping or touching intervals; input order must not matter; input must not be changed."""
    iv.sort()
    out = []
    for a, b in iv:
        if out and a < out[-1][1]:
            out[-1][1] = b
        else:
            out.append([a, b])
    return out

def total(iv):
    return sum(b - a for a, b in iv)
''')
w("t02", "test_intervals.py", '''
import unittest
from intervals import merge, total
class T(unittest.TestCase):
    def test_touch(self): self.assertEqual(merge([[1,2],[2,3]]), [[1,3]])
    def test_nested(self): self.assertEqual(merge([[1,10],[2,3]]), [[1,10]])
    def test_pure(self):
        x=[[5,6],[1,2]]; merge(x); self.assertEqual(x, [[5,6],[1,2]])
    def test_alias(self):
        x=[[1,2],[2,3]]; merge(x); self.assertEqual(x, [[1,2],[2,3]])
    def test_total_overlap(self): self.assertEqual(total([[0,4],[2,6]]), 6)
if __name__ == "__main__": unittest.main()
''')
TASKS["t03"] = "access.log is a web server log. Report: the five busiest IPs, the error rate (5xx) per hour, and any IP that looks like it is scanning for vulnerabilities, with evidence. Save the report as report.md."
L = []
for i in range(6000):
    h = i * 24 // 6000; ip = f"10.0.{R.randrange(4)}.{R.randrange(40)}"; p = R.choice(["/", "/a", "/b", "/api/v1/items", "/login", "/static/x.js"]); s = 200 if R.random() > (.02 if h != 14 else .3) else R.choice([500, 502, 503])
    if 9 <= h < 11 and R.random() < .15: ip = "203.0.113.77"; p = R.choice(["/.env", "/wp-admin", "/phpmyadmin", "/.git/config", "/etc/passwd"]); s = 404
    L.append(f'{ip} - - [22/Dec/2026:{h:02d}:{(i*7)%60:02d}:{i%60:02d} +0000] "GET {p} HTTP/1.1" {s} {R.randrange(100,9000)}')
w("t03", "access.log", "\n".join(L) + "\n")
TASKS["t04"] = "Write server.py, a small HTTP key-value service using only the Python standard library (PUT/GET/DELETE /kv/<key>, JSON errors, 404 for missing keys). Start it in the background, exercise every route with curl, include an error case, then stop it cleanly."
w("t04", "README.md", "Key-value service goes here.\n")
TASKS["t05"] = "report.py works but is one long function. Refactor it into small functions without changing its output, prove the output is byte-identical before and after, and add tests."
w("t05", "report.py", '''
import json
def main():
    d = json.load(open("sales.json")); t = {}; r = {}
    for x in d:
        if x["status"] == "ok":
            if x["region"] in t: t[x["region"]] += x["qty"] * x["price"]
            else: t[x["region"]] = x["qty"] * x["price"]
            if x["product"] in r: r[x["product"]] += x["qty"]
            else: r[x["product"]] = x["qty"]
    print("REGIONS")
    for k in sorted(t, key=lambda k: -t[k]): print(f"{k:<10}{t[k]:>12.2f}")
    print("PRODUCTS")
    for k in sorted(r, key=lambda k: (-r[k], k)): print(f"{k:<10}{r[k]:>8}")
    print("REFUNDS", sum(1 for x in d if x["status"] == "refund"))
main()
''')
w("t05", "sales.json", json.dumps([{"region": R.choice("NSEW"), "product": f"p{R.randrange(12)}", "qty": R.randrange(1, 9), "price": round(R.random() * 90, 2), "status": "ok" if R.random() > .1 else "refund"} for _ in range(900)]))
TASKS["t06"] = "Load orders.csv and customers.csv into SQLite, then answer with SQL: monthly revenue, the top 10 customers by revenue, and customers with no orders in the last 90 days of the data. Save the queries in queries.sql and results in results.txt."
w("t06", "customers.csv", "id,name\n" + "".join(f"{i},Customer {i}\n" for i in range(1, 121)))
w("t06", "orders.csv", "id,customer_id,date,amount\n" + "".join(f"{i},{R.randrange(1,111)},2026-{R.randrange(1,13):02d}-{R.randrange(1,29):02d},{R.random()*500:.2f}\n" for i in range(1, 2501)))
TASKS["t07"] = "This is a git repository. check.sh passes at the first commit and fails at the latest one. Find the commit that broke it (git bisect is fine), explain the cause in one sentence, fix it in a new commit and show check.sh passing."
TASKS["t08"] = "Finish wc2.c so that it behaves like wc (lines, words, bytes) for files and standard input, compile it with warnings as errors, and compare it with the real wc on at least five inputs, including an empty file and one with no final newline. Add a Makefile."
w("t08", "wc2.c", "#include <stdio.h>\nint main(int argc, char **argv) { (void)argc; (void)argv; puts(\"todo\"); return 0; }\n")
w("t08", "sample.txt", "one two  three\n\n\tfour five\nlast line without newline")
TASKS["t09"] = "slow.py is far too slow for n = 200000. Profile it, make it at least 50 times faster with the same results, and show timings and a check that old and new agree on small inputs."
w("t09", "slow.py", '''
import sys, random
def pairs(xs, target):
    """count pairs i<j with xs[i]+xs[j]==target"""
    c = 0
    for i in range(len(xs)):
        for j in range(i + 1, len(xs)):
            if xs[i] + xs[j] == target: c += 1
    return c
if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 2000
    r = random.Random(1); xs = [r.randrange(1000) for _ in range(n)]
    print(pairs(xs, 1000))
''')
TASKS["t10"] = "data.bin is in an undocumented record format made by an old program. Work out the layout, write decode.py that turns it into records.jsonl, and explain the layout in FORMAT.md. Hint: it starts with a magic number and a record count."
TASKS["t11"] = "Write backup.sh, an executable shell script that makes dated tar.gz backups of ./data into ./backups, keeps only the newest three, and refuses to run twice at the same time. Prove each of the three behaviours by running it."
for i in range(6): w("t11", f"data/file{i}.txt", f"content {i}\n" * (i + 1))
TASKS["t12"] = "jobs.py runs jobs in parallel but sometimes never finishes. Reproduce the hang (use timeouts), find the cause, fix it, and show 20 clean runs in a row."
w("t12", "jobs.py", '''
import threading, queue, random, time, sys
q = queue.Queue(maxsize=4); done = queue.Queue(maxsize=4)
def worker():
    while True:
        x = q.get()
        if x is None: return
        time.sleep(random.random() / 200); done.put(x * x)
def main(n=40):
    ws = [threading.Thread(target=worker) for _ in range(4)]
    for w in ws: w.start()
    for i in range(n): q.put(i)
    for w in ws: q.put(None)
    out = [done.get() for _ in range(n)]
    for w in ws: w.join()
    print(sum(out))
main()
''')
if __name__ == "__main__":
    import struct
    recs = [(i, R.randrange(2**31), R.random() * 100, f"item-{R.randrange(999)}") for i in range(300)]
    b = b"REC1" + struct.pack("<I", len(recs))
    for i, t, v, s in recs: b += struct.pack("<HIdB", i, t, v, len(s)) + s.encode()
    os.makedirs(f"{B}/seed/t10", exist_ok=True); open(f"{B}/seed/t10/data.bin", "wb").write(b)
    d = f"{B}/seed/t07"; subprocess.run(["rm", "-rf", d]); os.makedirs(d)
    env = dict(os.environ, GIT_AUTHOR_DATE="2026-12-01T00:00:00Z", GIT_COMMITTER_DATE="2026-12-01T00:00:00Z", GIT_AUTHOR_NAME="dev", GIT_AUTHOR_EMAIL="dev@example.invalid", GIT_COMMITTER_NAME="dev", GIT_COMMITTER_EMAIL="dev@example.invalid", GIT_CONFIG_GLOBAL="/dev/null", GIT_CONFIG_SYSTEM="/dev/null")
    g = lambda *a: subprocess.run(["git", "-C", d, *a], check=True, env=env, capture_output=True)
    g("init", "-q", "-b", "main"); open(f"{d}/check.sh", "w").write('#!/bin/sh\nout=$(python3 calc.py "2 + 3 * 4")\n[ "$out" = "14" ] && echo PASS || { echo "FAIL got $out"; exit 1; }\n'); os.chmod(f"{d}/check.sh", 0o755)
    good = "import sys, re\nP = {'+': 1, '-': 1, '*': 2, '/': 2}\ndef ev(s):\n    out, ops = [], []\n    def ap():\n        b, a, o = out.pop(), out.pop(), ops.pop(); out.append({'+': a + b, '-': a - b, '*': a * b, '/': a // b if b else 0}[o])\n    for t in re.findall(r'\\d+|[-+*/]', s):\n        if t.isdigit(): out.append(int(t))\n        else:\n            while ops and P[ops[-1]] >= P[t]: ap()\n            ops.append(t)\n    while ops: ap()\n    return out[0]\nprint(ev(sys.argv[1]))\n"
    for i in range(24):
        src = good if i < 15 else good.replace("'*': 2, '/': 2", "'*': 1, '/': 1")
        open(f"{d}/calc.py", "w").write(src + f"# rev {i}\n"); open(f"{d}/NOTES", "a").write(f"change {i}\n"); g("add", "-A"); g("commit", "-q", "-m", ["tidy notes", "update revision", "small cleanup"][i % 3] + f" {i}")
    json.dump(TASKS, open(f"{B}/tasks.json", "w"), indent=1); print(len(TASKS), "tasks")
