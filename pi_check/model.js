// Inside the sandbox: hands Pi the recorded commands, one bash call per message, then "done". Speaks the OpenAI chat completions stream. Starts Pi, unmodified.
const http = require("http"), fs = require("fs"), { spawn } = require("child_process");
const cmds = JSON.parse(fs.readFileSync("/play/commands.json")); let asked = 0;
const srv = http.createServer((q, r) => { let n = 0; q.on("data", d => n += d.length); q.on("end", () => {
  const i = asked++; r.writeHead(200, { "content-type": "text/event-stream" });
  const send = (delta, fin) => r.write("data: " + JSON.stringify({ id: "c" + i, object: "chat.completion.chunk", created: 1, model: "replay", choices: [{ index: 0, delta, finish_reason: fin }] }) + "\n\n");
  if (i < cmds.length) { send({ role: "assistant", tool_calls: [{ index: 0, id: "call_" + i, type: "function", function: { name: "bash", arguments: JSON.stringify(cmds[i]) } }] }, null); send({}, "tool_calls"); }
  else { send({ role: "assistant", content: "done" }, null); send({}, "stop"); }
  r.write("data: " + JSON.stringify({ id: "c" + i, object: "chat.completion.chunk", created: 1, model: "replay", choices: [], usage: { prompt_tokens: 1, completion_tokens: 1, total_tokens: 2 } }) + "\n\ndata: [DONE]\n\n"); r.end(); }); });
srv.listen(47811, "127.0.0.1", () => {
  const log = fs.openSync("/play/out/pi.log", "w");
  const p = spawn("/node/bin/node", ["/pi/node_modules/@earendil-works/pi-coding-agent/dist/bundle/cli.js", "--print", "--provider", "replay", "--model", "replay", "--tools", "bash", "--session-dir", "/play/out/session", "Do the task."],
    { cwd: "/workspace", stdio: ["ignore", log, log], env: { ...process.env, PATH: process.env.PATH + ":/node/bin", HOME: "/root", PI_OFFLINE: "1", PI_CODING_AGENT_DIR: "/play/agent" } });
  p.on("exit", (c, s) => { fs.writeFileSync("/play/out/exit.json", JSON.stringify({ code: c, signal: s, asked, commands: cmds.length })); process.exit(0); });
});
