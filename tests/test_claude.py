"""The Claude step against a local stand-in: what is sent, and how each kind of reply is treated."""
import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import anthropic
import pytest

from app import answer

PASSAGES = [{"title": "Manual", "page": 4, "section": "7. Códigos", "similarity": 0.85,
             "text": "Código\nE17 | Parar 30 minutos",
             "lines": [{"t": "Código", "b": [0, 0, 1, 1]}, {"t": "E17 | Parar 30 minutos", "b": [0, 0, 1, 1]}]}]


@pytest.fixture
def claude(monkeypatch):
    state = {"content": [], "stop_reason": "end_turn", "status": 200}

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            state["sent"] = json.loads(self.rfile.read(int(self.headers["content-length"])))
            body = json.dumps({
                "id": "msg_1", "type": "message", "role": "assistant", "model": "claude-opus-5-6",
                "content": state["content"], "stop_reason": state["stop_reason"], "stop_sequence": None,
                "usage": {"input_tokens": 1000, "output_tokens": 100}}
                if state["status"] == 200 else {"type": "error", "error": {"type": "authentication_error", "message": "x"}})
            self.send_response(state["status"])
            self.send_header("content-type", "application/json")
            self.end_headers()
            self.wfile.write(body.encode())

        def log_message(self, *_):
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    monkeypatch.setattr(answer, "client", anthropic.Anthropic(
        api_key="test", base_url=f"http://127.0.0.1:{server.server_port}", max_retries=0))
    monkeypatch.setattr(answer, "reserve_llm", lambda: True)
    yield state
    server.shutdown()


def cited(text):
    return {"type": "text", "text": text, "citations": [{
        "type": "content_block_location", "cited_text": "E17 | Parar 30 minutos", "document_index": 0,
        "document_title": "Manual, page 4", "start_block_index": 1, "end_block_index": 2, "file_id": None}]}


def test_cited_answer_points_to_the_line(claude):
    claude["content"] = [cited("Pará 30 minutos.")]
    out = answer.write("¿E17?", PASSAGES)
    assert out["found"] and out["mode"] == "ai"
    assert out["parts"] == [{"text": "Pará 30 minutos.", "cites": [{"passage": 0, "first": 1, "last": 1}]}]
    assert out["usage"]["usd"] == 0.006
    document = claude["sent"]["messages"][0]["content"][0]
    assert document["citations"] == {"enabled": True} and len(document["source"]["content"]) == 2


@pytest.mark.parametrize("content", [
    [{"type": "text", "text": answer.NOT_FOUND, "citations": None}],
    [{"type": "text", "text": "Son 10 días.", "citations": None}],  # sounds right, cites nothing
])
def test_ungrounded_answer_is_not_shown(claude, content):
    claude["content"] = content
    out = answer.write("¿?", PASSAGES)
    assert not out["found"] and out["parts"] == [] and out["mode"] == "ai"


def test_cut_off_answer_is_not_shown(claude):
    claude["content"], claude["stop_reason"] = [cited("Pará 30")], "max_tokens"
    assert not answer.write("¿?", PASSAGES)["found"]


def test_bad_key_falls_back_to_the_passage(claude):
    claude["status"] = 401
    out = answer.write("¿?", PASSAGES)
    assert out["mode"] == "excerpt" and out["parts"][0]["text"] == PASSAGES[0]["text"]
