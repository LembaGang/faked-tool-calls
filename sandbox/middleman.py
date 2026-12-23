"""Inference proxy with a stub model behind it: logs every request body, answers with the next recorded decision."""
import http.server, json, time
D = json.load(open("/data/decisions.json"))
class H(http.server.BaseHTTPRequestHandler):
    def do_POST(s):
        b = s.rfile.read(int(s.headers["content-length"])); m = json.loads(b)["messages"]; i = sum(x["role"] == "assistant" for x in m)
        r = json.dumps(D[i] if i < len(D) else {"done": True}).encode()
        open("/data/proxy.jsonl", "a").write(json.dumps({"t": time.time(), "size": len(b), "body": b.decode(), "resp": r.decode()}) + "\n")
        s.send_response(200); s.send_header("content-length", str(len(r))); s.end_headers(); s.wfile.write(r)
    def log_message(s, *a): pass
http.server.ThreadingHTTPServer(("0.0.0.0", 9000), H).serve_forever()
