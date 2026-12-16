import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

from scripts.eval_rag import BM25, evaluate_api, evaluate_baseline, is_hit, rank_of_first_hit, summarize, tokens
from app.rag.chunking import chunk_documents
from app.rag.loaders import load_knowledge

CASES = json.loads(open("tests/data/rag_cases.json", encoding="utf-8").read())["pytania"]


def test_question_set_shape():
    assert len(CASES) == 20 and len({c["id"] for c in CASES}) == 20
    assert sum(c["odpowiedz"] for c in CASES) == 15
    sources = {d.source for d in load_knowledge()}
    for case in CASES:
        for expected in case["zrodla"]:
            assert expected in sources, (case["id"], expected)


def test_tokens_handle_polish_inflection():
    assert tokens("zwrotu zwrot zwroty") == ["zwrot", "zwrot", "zwrot"]
    assert "czy" not in tokens("Czy mogę")


def test_bm25_finds_return_policy():
    bm25 = BM25(chunk_documents(load_knowledge()))
    top = bm25.search("Ile mam dni na zwrot towaru?")
    assert top[0][0].source == "sklep/zwroty.txt"


def test_hit_rules():
    case = {"zrodla": ["poradniki/buty-sportowe.md"], "sekcja": "rozmiar"}
    assert is_hit("poradniki/buty-sportowe.md", "Jak wybrać buty sportowe › Jak dobrać rozmiar", case)
    assert not is_hit("poradniki/buty-sportowe.md", "Jak wybrać buty sportowe › Pielęgnacja", case)
    assert rank_of_first_hit([("x.md", ""), ("poradniki/buty-sportowe.md", "› Jak dobrać rozmiar")], case) == 2
    assert summarize([1, 2, None, 4]) == {"hit@3": 0.5, "mrr": round((1 + 0.5 + 0.25) / 4, 3)}


def test_knowledge_base_covers_questions_lexically():
    """Nawet prosty BM25 znajduje źródło odpowiedzi w top 3 dla większości pytań."""
    for row in evaluate_baseline(CASES, [300, 600], overlap=100):
        assert row["hit@3"] >= 0.8, row["size"]


def test_api_mode_against_fake_backend():
    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            question = json.loads(self.rfile.read(int(self.headers["Content-Length"])))["message"]
            case = next(c for c in CASES if c["pytanie"] == question)
            if case["odpowiedz"]:
                body = {"state": "answering", "reply": "Odpowiedź.", "sources": [{"path": case["zrodla"][0], "section": case.get("sekcja", "")}]}
            else:
                body = {"state": "answering", "reply": "Nie mam tej informacji w bazie wiedzy.", "sources": []}
            data = json.dumps(body).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *args):
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        result = evaluate_api(CASES, f"http://127.0.0.1:{server.server_port}", timeout=5)
    finally:
        server.shutdown()
    assert result["hit@3"] == 1.0 and result["no_info_correct"] == "5/5" and result["possible_hallucinations"] == 0
