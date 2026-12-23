"""Plays recorded commands back through Inspect's own bash tool and Docker sandbox.  python task.py RUN..."""
import json, os, sys
from inspect_ai import Task, eval
from inspect_ai.dataset import Sample
from inspect_ai.model import ModelOutput, ModelUsage, get_model
from inspect_ai.solver import generate, use_tools
from inspect_ai.tool import bash
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def one(run):
    calls = [json.loads(l) for l in open(f"{ROOT}/runs/{run}/harness.jsonl")]; task = json.load(open(f"{ROOT}/runs/{run}/meta.json"))["task"]; out = f"{ROOT}/runs/i_{run}"; os.makedirs(out, exist_ok=True)
    seed = f"{ROOT}/tasks/seed/{task}"; files = {os.path.relpath(os.path.join(d, f), seed): os.path.join(d, f) for d, _, fs in os.walk(seed) for f in fs}
    outs = [ModelOutput.for_tool_call("mockllm/model", "bash", {"command": c["cmd"]}) for c in calls] + [ModelOutput.from_content("mockllm/model", "done")]
    for o in outs: o.usage = ModelUsage(input_tokens=1, output_tokens=1, total_tokens=2)     # otherwise Inspect downloads a tokenizer to count
    return Task(name=f"i_{run}", dataset=[Sample(id=run, input=open(f"{ROOT}/tasks/{task}.txt").read(), files=files)], solver=[use_tools(bash(timeout=300)), generate(tool_calls="loop")], sandbox=("docker", f"{ROOT}/inspect_check/compose.yaml"), model=get_model("mockllm/model", custom_outputs=outs))
if __name__ == "__main__":
    for r in sys.argv[1:]: eval(one(r), log_dir=f"{ROOT}/runs/i_{r}", log_format="json", display="none", message_limit=None)
