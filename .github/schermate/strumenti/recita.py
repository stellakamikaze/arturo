"""Un server locale che sta al posto dell'API di Anthropic e recita un copione: una lista di turni, ognuno una lista di blocchi.
Solo 127.0.0.1. Le chiamate secondarie (titoli, riassunti) ricevono un testo corto e non consumano il copione."""
import json, sys, threading, time, uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

class Recita:
    def __init__(self, copione, registro):
        self.copione, self.n, self.reg = list(copione), 0, open(registro, "w")
        self.lock = threading.Lock()
        io = self
        class H(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"
            def log_message(self, *a): pass
            def corpo(self, dati, tipo="application/json", stato=200):
                self.send_response(stato); self.send_header("content-type", tipo); self.send_header("content-length", str(len(dati))); self.end_headers(); self.wfile.write(dati)
            def do_GET(self): self.corpo(b"{}", stato=404)
            do_HEAD = do_GET
            def do_POST(self):
                q = json.loads(self.rfile.read(int(self.headers.get("content-length") or 0)) or b"{}")
                if "count_tokens" in self.path: return self.corpo(b'{"input_tokens": 9000}')
                if "/v1/messages" not in self.path: return self.corpo(b"{}")
                nomi = [t.get("name") for t in q.get("tools") or []]
                vero = "Bash" in nomi and len(nomi) > 5
                with io.lock:
                    if vero and io.n < len(io.copione): blocchi = io.copione[io.n]; io.n += 1
                    else: blocchi = [{"type": "text", "text": "Va bene."}]
                    ult = q.get("messages", [{}])[-1]
                    io.reg.write(json.dumps({"vero": vero, "modello": q.get("model"), "n": io.n, "tools": len(nomi), "ultimo": ult}, ensure_ascii=False)[:6000] + "\n"); io.reg.flush()
                ev, uso = [], {"input_tokens": 12000, "cache_creation_input_tokens": 0, "cache_read_input_tokens": 26000, "output_tokens": 300}
                mid = "msg_" + uuid.uuid4().hex[:24]
                ferma = "tool_use" if any(b["type"] == "tool_use" for b in blocchi) else "end_turn"
                ev.append(("message_start", {"message": {"id": mid, "type": "message", "role": "assistant", "model": q.get("model"), "content": [], "stop_reason": None, "stop_sequence": None, "usage": uso}}))
                for i, b in enumerate(blocchi):
                    if b["type"] == "text":
                        ev += [("content_block_start", {"index": i, "content_block": {"type": "text", "text": ""}}), ("content_block_delta", {"index": i, "delta": {"type": "text_delta", "text": b["text"]}})]
                    else:
                        ev += [("content_block_start", {"index": i, "content_block": {"type": "tool_use", "id": "toolu_" + uuid.uuid4().hex[:24], "name": b["name"], "input": {}}}),
                               ("content_block_delta", {"index": i, "delta": {"type": "input_json_delta", "partial_json": json.dumps(b["input"], ensure_ascii=False)}})]
                    ev.append(("content_block_stop", {"index": i}))
                ev += [("message_delta", {"delta": {"stop_reason": ferma, "stop_sequence": None}, "usage": {"output_tokens": 300}}), ("message_stop", {})]
                if not q.get("stream"):
                    return self.corpo(json.dumps({"id": mid, "type": "message", "role": "assistant", "model": q.get("model"), "content": [b if b["type"] == "text" else {**b, "id": "toolu_" + uuid.uuid4().hex[:24]} for b in blocchi], "stop_reason": ferma, "stop_sequence": None, "usage": uso}).encode())
                self.corpo("".join("event: %s\ndata: %s\n\n" % (t, json.dumps({"type": t, **d}, ensure_ascii=False)) for t, d in ev).encode(), "text/event-stream")
        self.s = ThreadingHTTPServer(("127.0.0.1", 0), H); self.porta = self.s.server_address[1]
        threading.Thread(target=self.s.serve_forever, daemon=True).start()
    def chiudi(self): self.s.shutdown()
