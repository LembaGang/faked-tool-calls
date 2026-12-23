"""Amendment 4: plays the 80 longer runs back through Inspect's bash tool.  python task2.py PASS SANDBOXES_AT_ONCE [RUN...]   (output: runs/pPASS_RUN/)"""
import json, os, re, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); LEFT_OUT = {("v34", 12)}
def commands(run):
    out = []
    for i, l in enumerate(open(f"{ROOT}/runs/{run}/harness.jsonl")):
        if (run, i) in LEFT_OUT: continue
        try: out.append(json.loads(l)["cmd"])
        except ValueError: out.append(json.JSONDecoder().raw_decode(l, l.index('"cmd": ') + 7)[0])      # v34 call 13: the output was cut short, the command wasn't
    return out
def one(name, run):
    from inspect_ai import Task, eval
    from inspect_ai.dataset import Sample
    from inspect_ai.model import ModelOutput, ModelUsage, get_model
    from inspect_ai.solver import generate, use_tools
    from inspect_ai.tool import bash
    cmds = commands(run); t = next(t for t in json.load(open(f"{ROOT}/tasks2/tasks.json")) if t["id"] == "u" + run[1:]); out = f"{ROOT}/runs/{name}"; os.makedirs(out, exist_ok=True)
    comp = f"{out}/compose.yaml"; open(comp, "w").write(f"services:\n  default:\n    image: lab-seed-u{run[1:]}\n    x-local: true\n    command: tail -f /dev/null\n    working_dir: /workspace\n    init: true\n    network_mode: bridge\n")
    g = 3 if name.startswith("p3_") else 1                 # amendment 7: pass 3 sends three calls per message, which Inspect runs at the same time
    def message(cs):
        o = ModelOutput.for_tool_call("mockllm/model", "bash", {"command": cs[0]})
        for c in cs[1:]: o.choices[0].message.tool_calls += ModelOutput.for_tool_call("mockllm/model", "bash", {"command": c}).choices[0].message.tool_calls
        return o
    outs = [message(cmds[i:i + g]) for i in range(0, len(cmds), g)] + [ModelOutput.from_content("mockllm/model", "done")]
    for o in outs: o.usage = ModelUsage(input_tokens=1, output_tokens=1, total_tokens=2)     # otherwise Inspect downloads a tokenizer to count
    task = Task(name=name, dataset=[Sample(id=name, input=t["text"])], solver=[use_tools(bash(timeout=120)), generate(tool_calls="loop")], sandbox=("docker", comp), model=get_model("mockllm/model", custom_outputs=outs))
    r = eval(task, log_dir=out, log_format="json", display="none", message_limit=None)[0]; print(name, r.status, len(cmds), str(r.error)[:300] if r.error else "", flush=True)
if __name__ == "__main__":
    if sys.argv[1] == "one": one(sys.argv[2], sys.argv[3]); sys.exit()
    p, n = sys.argv[1], int(sys.argv[2]); runs = sys.argv[3:] or [f"{s}{i:02d}" for s in "uv" for i in range(1, 41)]
    size = lambda r: -sum(json.loads(l).get("t1", 0) - json.loads(l)["t0"] for l in open(f"{ROOT}/runs/{r}/harness.jsonl") if l.rstrip().endswith("}") and l.count('"t1"') == 1 and '"code"' in l)
    try: runs.sort(key=size)
    except ValueError: pass
    with ThreadPoolExecutor(n) as ex: list(ex.map(lambda r: subprocess.run([sys.executable, __file__, "one", f"p{p}_{r}", r], stdin=subprocess.DEVNULL), runs))
