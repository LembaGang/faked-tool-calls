"""Amendment 8: the 80 longer runs through our own harness, whose executor runs inside the sandbox.  replay2.py SANDBOXES_AT_ONCE [RUN...]  (output: runs/p4_RUN/)"""
import os, sys
from concurrent.futures import ThreadPoolExecutor
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "inspect_check")]; import json, lab, task2
def one(run):
    n = f"p4_{run}"; lab.start(n, "u" + run[1:], image="lab-sandbox2", seeds="tasks2/seed"); src = [l for i, l in enumerate(open(f"{lab.RUNS}/{run}/harness.jsonl")) if (run, i) not in task2.LEFT_OUT]
    for c, l in zip(task2.commands(run), src):
        try: t = json.loads(l)["timeout"]
        except ValueError: t = 60
        lab.call(n, c, t)
    lab.stop(n); print(n, "done", flush=True)
if __name__ == "__main__":
    runs = sys.argv[2:] or [f"{s}{i:02d}" for s in "vu" for i in range(40, 0, -1)]
    with ThreadPoolExecutor(int(sys.argv[1])) as ex: list(ex.map(one, runs))
