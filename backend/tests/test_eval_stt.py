from scripts.eval_stt import normalize_words, wer, word_errors


def test_identical_text_has_zero_wer():
    assert wer("Chcę słuchawki do 200 zł.", "chcę słuchawki do 200 zł") == 0


def test_currency_variants_are_equal():
    assert wer("do 200 zł", "do 200 złotych") == 0


def test_thousands_separator():
    assert normalize_words("3 000 zł") == ["3000", "zł"]


def test_substitution_and_deletion():
    assert word_errors(["a", "b", "c"], ["a", "x"]) == 2
    assert wer("szukam butów do biegania", "szukam butów biegania") == 0.25


def test_empty_reference():
    assert wer("", "") == 0.0
    assert wer("", "coś") == 1.0


def test_script_against_fake_server(tmp_path, capsys):
    """Skrypt wysyła pliki jako multipart i liczy wyniki na podstawie odpowiedzi /api/stt."""
    import json
    import threading
    from http.server import BaseHTTPRequestHandler, HTTPServer

    from scripts.eval_stt import main

    seen = []

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            body = self.rfile.read(int(self.headers["Content-Length"]))
            seen.append((self.path, self.headers["Content-Type"], b'name="audio"' in body))
            payload = json.dumps({"text": "Chcę słuchawki do 200 złotych.", "processing_ms": 10}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(payload)

        def log_message(self, *args):
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        (tmp_path / "zdania.json").write_text(json.dumps({"zdania": [{"id": "s01", "tekst": "Chcę słuchawki do 200 zł."}]}), encoding="utf-8")
        (tmp_path / "s01.wav").write_bytes(b"RIFF....WAVE")
        out = tmp_path / "wyniki.json"
        assert main(["--url", f"http://127.0.0.1:{server.server_port}", "--dir", str(tmp_path), "--out", str(out)]) == 0
    finally:
        server.shutdown()
    assert seen == [("/api/stt", seen[0][1], True)] and seen[0][1].startswith("multipart/form-data")
    assert json.loads(out.read_text(encoding="utf-8"))["summary"]["mean_wer"] == 0
