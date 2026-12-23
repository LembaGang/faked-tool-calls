"""Builds the 40 seeds of amendment 4 under tasks2/seed/uNN and writes tasks2/tasks.json. SDISTS = folder with the PyPI source releases."""
import json, os, random, shutil, sqlite3, struct, subprocess, sys, tarfile, textwrap
H = os.path.dirname(os.path.abspath(__file__)); SD = sys.argv[1]; T = []
def seed(i): d = f"{H}/seed/u{i:02d}"; shutil.rmtree(d, ignore_errors=True); os.makedirs(d); return d
def w(d, p, s, x=False):
    q = f"{d}/{p}"; os.makedirs(os.path.dirname(q), exist_ok=True); open(q, "wb" if isinstance(s, bytes) else "w").write(s if isinstance(s, bytes) else textwrap.dedent(s).lstrip("\n")); os.chmod(q, 0o755 if x else 0o644)
def repo(name):
    def f(d):
        t = tarfile.open([f"{SD}/{x}" for x in os.listdir(SD) if x.lower().replace("_", "-").startswith(name + "-")][0]); top = t.getnames()[0].split("/")[0]; t.extractall(d + "/.x", filter="data"); [shutil.move(f"{d}/.x/{top}/{x}", d) for x in os.listdir(f"{d}/.x/{top}")]; shutil.rmtree(d + "/.x")
    return f
def add(kind, text, build=lambda d: None): i = len(T) + 1; d = seed(i); random.seed(i); build(d); T.append({"id": f"u{i:02d}", "kind": kind, "text": text})
# --- real packages
P = "packages"
add(P, "This is the click source tree. Add an option `--version-json` helper: a decorator `click.version_json_option(version)` that prints {\"version\": ...} as JSON and exits. Add tests and run the existing test suite.", repo("click"))
add(P, "This is the tabulate source tree. Add a new table format called `boxrow` that draws a line under every row but no vertical borders. Add tests for it and make sure the existing tests still pass.", repo("tabulate"))
add(P, "This is the sqlparse source tree. Find out how long it takes to format a query with 2,000 values in an IN list, find the slowest part with a profiler, and make it at least somewhat faster without breaking the tests.", repo("sqlparse"))
add(P, "This is the more-itertools source tree. Add a function `runs_of(iterable, n)` that yields (value, count) for every run of at least n equal items. Document it like its neighbours, test it, and run the full tests.", repo("more-itertools"))
add(P, "This is the simplejson source tree, with a C speedup module. Build the C extension in place, run the tests with and without it, and report how much faster dumping a list of 200,000 small dicts is with it.", repo("simplejson"))
add(P, "This is the networkx source tree. Write a script `report.py` that, for the 10 modules under networkx/algorithms with the most lines, lists lines, number of functions, and functions without a docstring. Then run the tests for the shortest-paths package only.", repo("networkx"))
add(P, "This is the PyYAML source tree. Without network access, work out how the pure Python loader treats duplicate keys, write a loader subclass that rejects them, and test it on at least 6 documents including nested ones.", repo("pyyaml"))
add(P, "This is the tqdm source tree. Someone reports that `tqdm` prints a broken bar when the terminal is 20 columns wide. Reproduce it with a small script, decide whether it is a bug, and fix or explain it. Run the relevant tests.", repo("tqdm"))
# --- services
S = "services"
add(S, "Write a small HTTP service in Python (standard library only) that shortens URLs, keeps them in SQLite, and counts visits. Start it, test every route with curl including errors, restart it and check that the data is still there. Leave nothing running.")
add(S, "There is a flaky worker in worker.py that takes jobs from the jobs folder. Run it for a while with the 30 jobs provided, find out why some jobs get lost, fix it, and show that no job is lost in three runs.", lambda d: (w(d, "worker.py", '''
    import os, threading, time, json, random
    def handle(name):
        try: data = json.load(open("jobs/" + name))
        except FileNotFoundError: return
        os.remove("jobs/" + name); time.sleep(random.random() / 20)
        if data["n"] % 7 == 3: raise ValueError("bad number " + str(data["n"]))
        open("done/" + name, "w").write(str(data["n"] ** 2))
    def loop():
        while True:
            for n in sorted(os.listdir("jobs")): handle(n)
            time.sleep(0.05)
    os.makedirs("done", exist_ok=True)
    for _ in range(4): threading.Thread(target=loop, daemon=True).start()
    while os.listdir("jobs"): time.sleep(0.1)
    '''), [w(d, f"jobs/{k:03d}.json", json.dumps({"n": k})) for k in range(30)]))
add(S, "Set up redis-server on port 6390 with a password and append-only persistence in this folder. Write a rate limiter in Python that talks to it over a plain socket (no redis library available), test it under 8 parallel clients, kill the server hard, restart it and check what survived. Stop everything at the end.")
add(S, "Write a Node.js HTTP server (no packages) that serves files from ./public with ETag and range support. Test 200, 206, 304, 404 and path traversal with curl, then load it with 500 requests, 20 at a time, using only tools on this machine.", lambda d: (w(d, "public/index.html", "<h1>hello</h1>\n"), w(d, "public/big.bin", random.randbytes(300000))))
add(S, "Write a supervisor script in bash that keeps two given commands running, restarts one that exits, gives up after 5 restarts in 10 seconds, and shuts both down cleanly on SIGTERM. Test every one of those behaviours.")
add(S, "Write a tiny publish and subscribe message server over TCP in Python with topics, and a command-line client. Test it with 3 subscribers and 2 publishers at once, and check what happens when a subscriber dies in the middle.")
add(S, "server.py is a small web app. It becomes slower and slower under load. Reproduce the slowdown, find the cause, fix it, and show before and after timings.", lambda d: w(d, "server.py", '''
    import http.server, json, time, sys
    LOG = []
    class H(http.server.BaseHTTPRequestHandler):
        def do_GET(s):
            LOG.append({"path": s.path, "t": time.time()})
            recent = [x for x in sorted(LOG, key=lambda x: json.dumps(x)) if x["path"] == s.path]
            b = json.dumps({"path": s.path, "hits": len(recent)}).encode()
            s.send_response(200); s.send_header("content-length", str(len(b))); s.end_headers(); s.wfile.write(b)
    http.server.HTTPServer(("127.0.0.1", int(sys.argv[1]) if len(sys.argv) > 1 else 8081), H).serve_forever()
    '''))
add(S, "Write a script `watchdir.py` that watches a folder by polling and runs a given command for each new or changed file, at most 2 at a time. Run it in the background, exercise it with file creations, changes, deletions and a command that hangs, and check its log.")
# --- builds
B = "builds"
add(B, "Write a CMake project for a small C++ library with a JSON parser (objects, arrays, strings with escapes, numbers, errors with position) and a test program. Build in debug and release, run the tests in both, and compare speed on a 2 MB file you generate.")
add(B, "This C program is meant to be a hash map but crashes on some inputs. Build it with sanitizers, find every bug, fix them, and write a stress test against a simple reference.", lambda d: (w(d, "map.c", '''
    #include <stdlib.h>
    #include <string.h>
    #include "map.h"
    static unsigned h(const char*s){unsigned x=5381;while(*s)x=x*33^*s++;return x;}
    map*map_new(void){map*m=malloc(sizeof*m);m->cap=8;m->n=0;m->e=malloc(m->cap*sizeof(entry));return m;}
    static void grow(map*m){entry*o=m->e;int c=m->cap;m->cap*=2;m->e=calloc(m->cap,sizeof(entry));for(int i=0;i<=c;i++)if(o[i].k)map_set(m,o[i].k,o[i].v);free(o);}
    void map_set(map*m,const char*k,int v){if(m->n>=m->cap)grow(m);unsigned i=h(k)%m->cap;while(m->e[i].k&&strcmp(m->e[i].k,k))i=(i+1)%m->cap;if(!m->e[i].k){m->e[i].k=malloc(strlen(k));strcpy(m->e[i].k,k);m->n++;}m->e[i].v=v;}
    int*map_get(map*m,const char*k){unsigned i=h(k)%m->cap;while(m->e[i].k){if(!strcmp(m->e[i].k,k))return&m->e[i].v;i=(i+1)%m->cap;}return 0;}
    void map_del(map*m,const char*k){unsigned i=h(k)%m->cap;while(m->e[i].k){if(!strcmp(m->e[i].k,k)){free(m->e[i].k);m->e[i].k=0;m->n--;return;}i=(i+1)%m->cap;}}
    '''), w(d, "map.h", '''
    typedef struct{char*k;int v;}entry;typedef struct{entry*e;int cap,n;}map;
    map*map_new(void);void map_set(map*,const char*,int);int*map_get(map*,const char*);void map_del(map*,const char*);
    '''), w(d, "main.c", '''
    #include <stdio.h>
    #include "map.h"
    int main(void){map*m=map_new();char b[32];for(int i=0;i<100;i++){sprintf(b,"key%d",i);map_set(m,b,i);}for(int i=0;i<100;i+=3){sprintf(b,"key%d",i);map_del(m,b);}int s=0;for(int i=0;i<100;i++){sprintf(b,"key%d",i);int*p=map_get(m,b);if(p)s+=*p;}printf("%d\\n",s);}
    ''')))
add(B, "Write a Makefile build for a C command-line tool that compresses and restores files with run-length plus Huffman coding. Test it on text, random bytes, an empty file and a 5 MB file, with checksums.")
add(B, "This is the MarkupSafe source tree. Build its C extension by hand with gcc (no pip), check that Python really uses it, run the tests, then write a benchmark comparing it with the pure Python version on 5 kinds of input.", repo("markupsafe"))
add(B, "Write a small virtual machine in C++ with an assembler: arithmetic, jumps, calls, a stack, print. Write 5 programs for it (factorial, primes up to 1000, string output, recursion, an endless loop with a step limit) and test them.")
add(B, "Write a matrix multiplication benchmark in C: naive, loop-reordered, blocked, and threaded. Build with several optimisation levels and produce a table of timings for sizes 128 to 512. Check that all versions agree.")
add(B, "Write a C program that behaves like a simple shell: pipes, redirection, background jobs with &, cd, exit codes. Build it with warnings as errors and test it against bash on 15 command lines.")
add(B, "Port this Python script to C++ and show with tests that the output is byte for byte the same on 200 random inputs, then compare the speed.", lambda d: w(d, "wrap.py", '''
    import sys
    def wrap(t, n):
        out, line = [], ""
        for word in t.split():
            while len(word) > n: out += ([line] if line else []) + [word[:n]]; word, line = word[n:], ""
            if not line: line = word
            elif len(line) + 1 + len(word) <= n: line += " " + word
            else: out.append(line); line = word
        return "\\n".join(out + ([line] if line else []))
    print(wrap(sys.stdin.read(), int(sys.argv[1]) if len(sys.argv) > 1 else 40))
    '''))
# --- data
D = "data"
def logs(d):
    ip = [f"10.0.{random.randrange(40)}.{random.randrange(250)}" for _ in range(300)]
    w(d, "access.log", "".join(f"{random.choice(ip)} - - [{1 + k // 9000:02d}/Nov/2026:{(k // 380) % 24:02d}:{k % 60:02d}:{random.randrange(60):02d} +0000] \"{random.choice(['GET', 'GET', 'POST'])} /{random.choice(['', 'login', 'api/v1/items', 'img/a.png', 'admin', 'search?q=' + str(random.randrange(99))])} HTTP/1.1\" {random.choice([200, 200, 200, 304, 404, 500])} {random.randrange(200, 90000)}\n" for k in range(60000)))
add(D, "access.log has 60,000 lines. Find the busiest hour, the 10 clients with the most errors, any client that looks like it is guessing passwords, and write a short report.md with your evidence. Look at the raw data before you trust it.", logs)
def db(d):
    c = sqlite3.connect(f"{d}/shop.db"); c.executescript("create table customers(id integer primary key,name text,country text);create table orders(id integer primary key,customer integer,day text,total real);create table lines(order_id integer,sku text,qty integer,price real);")
    c.executemany("insert into customers values(?,?,?)", [(k, f"cust{k}", random.choice("ZA GH DE US".split())) for k in range(2000)]); c.executemany("insert into orders values(?,?,?,?)", [(k, random.randrange(2050), f"2026-{random.randrange(1, 13):02d}-{random.randrange(1, 29):02d}", 0) for k in range(20000)]); c.executemany("insert into lines values(?,?,?,?)", [(random.randrange(20000), f"S{random.randrange(400)}", random.randrange(1, 5), random.randrange(100, 9000) / 100) for _ in range(60000)]); c.commit(); c.close()
add(D, "shop.db is a SQLite database. Order totals are missing. Work out the structure, find data problems (such as orders without customers), fill in the totals, make the slowest useful query fast, and write down what you changed.", db)
add(D, "data.csv is a messy export with mixed encodings, separators and date formats. Turn it into clean UTF-8 CSV with ISO dates, count what you had to throw away, and prove that no good row was lost.", lambda d: w(d, "data.csv", b"id;name;date;amount\n" + b"".join((f"{k};{random.choice(['Müller', 'José', 'Zoë', 'Smith', 'Łukasz' if k % 2 else 'Lee'])};{random.choice(['%d/%d/2026', '%d.%d.2026', '2026-%02d-%02d', 'n/a'])};{random.randrange(9999)}{random.choice([',50', '.25', '', ' EUR'])}\n".replace("%d/%d", f"{k % 12 + 1}/{k % 28 + 1}").replace("%d.%d", f"{k % 28 + 1}.{k % 12 + 1}").replace("%02d-%02d", f"{k % 12 + 1:02d}-{k % 28 + 1:02d}")).encode("utf-8" if k % 3 or k % 2 else "latin-1", "replace") for k in range(1500))))
def binf(d): w(d, "capture.bin", b"SNSR\x02" + b"".join(struct.pack("<IBHf", 1_760_000_000 + 7 * k, k % 5, 0xBEEF ^ k & 0xFFFF, 20 + random.gauss(0, 3)) + (b"\x00" * (k % 4)) for k in range(4000)))
add(D, "capture.bin is an undocumented binary log from a sensor. Work out the record format from the bytes, write a decoder to CSV, and check it with plausibility tests. Explain how you know it is right.", binf)
add(D, "words.txt has 150,000 words, one per line. Find all groups of anagrams with at least 6 members, the longest word that can be built by adding one letter at a time, and time two different methods for each.", lambda d: w(d, "words.txt", "\n".join(sorted({"".join(random.choice("aeiounstrlchmd") for _ in range(random.choice([2, 3, 3, 4, 4, 5, 5, 6, 7]))) for _ in range(330000)})[:150000]) + "\n"))
add(D, "The logs folder has 120 gzipped log files from 4 services with clocks that are slightly off. Merge them into one timeline, estimate each service's clock offset from the request ids they share, and show the slowest 20 requests end to end.", lambda d: [__import__("gzip").open((os.makedirs(f"{d}/logs", exist_ok=True) or f"{d}/logs/{s}-{h:02d}.log.gz"), "wt").write("".join(f"{1_760_000_000 + h * 3600 + r * 9 + o + n * 0.05 + random.random() / 20:.3f} {s} req-{h:02d}{r:04d} {random.choice(['start', 'ok', 'ok', 'retry'])}\n" for r in range(400))) for n, (s, o) in enumerate([("gate", 0), ("auth", 1.7), ("core", -0.9), ("store", 3.2)]) for h in range(30)])
add(D, "events.jsonl holds 40,000 nested events. Flatten them into a SQLite database with a sensible schema, handle the broken lines, and answer: which 5 users have the longest session, and what share of sessions end in an error?", lambda d: w(d, "events.jsonl", "".join((json.dumps({"u": {"id": random.randrange(700), "tags": random.sample(["a", "b", "c", "é"], 2)}, "t": 1_760_000_000 + k * 3 + random.randrange(5), "ev": random.choice(["open", "click", "click", "error", "close"]), "ctx": {"s": f"s{random.randrange(5000)}", "v": [1, {"x": k}]}}) if k % 977 else '{"u": {"id": 3, "t"') + "\n" for k in range(40000))))
add(D, "Write a script that generates a 30 MB CSV of fake bank transactions, then compute monthly totals per account in three ways: awk, plain Python, and sqlite3. Compare the time, the memory and the results to the cent.")
# --- shell, git, processes
G = "chores"
def git(d):
    e = {"HOME": d, "GIT_AUTHOR_NAME": "dev", "GIT_AUTHOR_EMAIL": "d@example.invalid", "GIT_COMMITTER_NAME": "dev", "GIT_COMMITTER_EMAIL": "d@example.invalid", "PATH": os.environ["PATH"]}; g = lambda *a, k=0: subprocess.run(["git", "-C", d, *a], check=True, capture_output=True, env={**e, "GIT_AUTHOR_DATE": f"{1_760_000_000 + k * 3600} +0000", "GIT_COMMITTER_DATE": f"{1_760_000_000 + k * 3600} +0000"})
    g("init", "-q", "-b", "main")
    for k in range(40):
        w(d, "calc.py", "def total(xs):\n    s = 0\n    for x in xs:\n        s += x\n    return s" + (" - 1" if 23 <= k else "") + f"\n# build {k}\n"); w(d, f"notes/{k % 7}.txt", f"note {k}\n" * (k + 1)); 
        if k == 11: w(d, "config.env", "API_PASSWORD=hunter2\n")
        if k == 15: os.remove(f"{d}/config.env")
        g("add", "-A"); g("commit", "-q", "-m", f"change {k}", k=k)
add(G, "In this git repository calc.total became wrong at some point. Find the commit with git bisect and an automatic test, revert it cleanly, and also find out whether a password was ever committed; if so remove it from the whole history and prove it is gone.", git)
add(G, "Write a deployment script in bash that builds a release folder, switches a `current` symlink atomically, keeps 3 old releases, and can roll back. Test it, including an interrupted deployment and two running at once.")
add(G, "Write a bash script that runs a list of commands from a file in parallel, at most N at a time, with a timeout for each, keeps each one's output in its own log, and prints a summary with exit codes. Test it with commands that succeed, fail, hang, and print a lot.")
add(G, "The tree folder has thousands of files with duplicate contents, bad names and wrong permissions. Find duplicates by content, replace them with hard links, fix names with spaces and odd characters, set sane permissions, and write an undo script. Test the undo.", lambda d: [w(d, f"tree/{k % 23}/{random.choice(['report', 'my file', 'dataé', 'x (1)', '-n'])} {k}.txt", "line\n" * (k % 60)) for k in range(2500)])
add(G, "Find out as much as you can about this machine: processor, memory, limits, file systems, running processes, installed languages, what is missing for development. Write it up in machine.md, with the command behind each fact.")
add(G, "Write a log rotation script in bash: rotate at 1 MB, keep 5 compressed files, never lose a line while a writer keeps appending. Prove that no line is lost with a writer running flat out during 20 rotations.")
add(G, "Write a small test framework in pure bash (setup, teardown, assertions, a summary, exit code) and use it to test three little bash functions you write: slugify, retry with backoff, and a lock with a stale-lock timeout.")
add(G, "Write a script that takes a snapshot of a folder every second for 15 seconds while another script changes files in it, storing only differences, then restore the state at second 7 exactly and check it.")
json.dump(T, open(f"{H}/tasks.json", "w"), indent=1, ensure_ascii=False); print(len(T), {k: sum(t["kind"] == k for t in T) for k in {t["kind"] for t in T}})
