"""Ocena rozpoznawania mowy przez API (część zadania L6-AB1).

Wysyła nagrania z tests/data/stt do POST /api/stt i porównuje transkrypcje z oczekiwanym
tekstem z zdania.json. Korzysta tylko z kontraktu API, więc działa z każdą konfiguracją modelu.

    python scripts/eval_stt.py --url http://localhost:8000 --label small --out wyniki-small.json
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.request
import uuid
from pathlib import Path

AUDIO_EXT = (".webm", ".ogg", ".wav", ".mp3", ".m4a")
MIME = {".webm": "audio/webm", ".ogg": "audio/ogg", ".wav": "audio/wav", ".mp3": "audio/mpeg", ".m4a": "audio/mp4"}


def normalize_words(text: str) -> list[str]:
    """Małe litery, bez interpunkcji; „zł” i „złotych” liczą się jako to samo słowo."""
    text = unicodedata.normalize("NFC", text.lower())
    text = re.sub(r"(\d)\s+(\d{3})\b", r"\1\2", text)          # 3 000 -> 3000
    text = re.sub(r"[^\w\s]", " ", text)
    words = text.split()
    return ["zł" if w in {"zł", "zl", "złotych", "złote", "złoty", "pln"} else w for w in words]


def word_errors(reference: list[str], hypothesis: list[str]) -> int:
    """Odległość edycyjna na poziomie słów (podstawienia + usunięcia + wstawienia)."""
    prev = list(range(len(hypothesis) + 1))
    for i, ref_word in enumerate(reference, 1):
        cur = [i] + [0] * len(hypothesis)
        for j, hyp_word in enumerate(hypothesis, 1):
            cost = 0 if ref_word == hyp_word else 1
            cur[j] = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + cost)
        prev = cur
    return prev[-1]


def wer(reference: str, hypothesis: str) -> float:
    ref, hyp = normalize_words(reference), normalize_words(hypothesis)
    if not ref:
        return 0.0 if not hyp else 1.0
    return word_errors(ref, hyp) / len(ref)


def post_audio(url: str, path: Path, timeout: float) -> tuple[int, dict]:
    boundary = uuid.uuid4().hex
    body = b"".join([
        f"--{boundary}\r\n".encode(),
        f'Content-Disposition: form-data; name="audio"; filename="{path.name}"\r\n'.encode(),
        f"Content-Type: {MIME.get(path.suffix.lower(), 'application/octet-stream')}\r\n\r\n".encode(),
        path.read_bytes(),
        f"\r\n--{boundary}--\r\n".encode(),
    ])
    req = urllib.request.Request(url, data=body, method="POST",
                                 headers={"Content-Type": f"multipart/form-data; boundary={boundary}"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as res:
            return res.status, json.loads(res.read() or b"{}")
    except urllib.error.HTTPError as err:
        try:
            return err.code, json.loads(err.read() or b"{}")
        except json.JSONDecodeError:
            return err.code, {}


def find_audio(directory: Path, sentence_id: str) -> Path | None:
    for ext in AUDIO_EXT:
        candidate = directory / f"{sentence_id}{ext}"
        if candidate.exists():
            return candidate
    return None


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--url", default="http://localhost:8000", help="adres backendu")
    parser.add_argument("--dir", default=str(Path(__file__).resolve().parents[1] / "tests" / "data" / "stt"))
    parser.add_argument("--label", default="", help="nazwa konfiguracji, np. model small")
    parser.add_argument("--out", help="plik JSON z wynikami")
    parser.add_argument("--timeout", type=float, default=120)
    args = parser.parse_args(argv)

    directory = Path(args.dir)
    sentences = json.loads((directory / "zdania.json").read_text(encoding="utf-8"))["zdania"]
    endpoint = args.url.rstrip("/") + "/api/stt"
    results = []

    print(f"{'id':4} {'WER':>6} {'czas':>7}  rozpoznany tekst")
    for s in sentences:
        path = find_audio(directory, s["id"])
        if not path:
            continue
        started = time.perf_counter()
        status, data = post_audio(endpoint, path, args.timeout)
        elapsed_ms = round((time.perf_counter() - started) * 1000)
        if status != 200:
            print(f"{s['id']:4} {'błąd':>6} {elapsed_ms:>5}ms  HTTP {status} {data.get('error', '')}")
            results.append({"id": s["id"], "error": data.get("error") or f"HTTP {status}", "time_ms": elapsed_ms})
            continue
        text = data.get("text", "")
        score = wer(s["tekst"], text)
        print(f"{s['id']:4} {score:6.0%} {elapsed_ms:>5}ms  {text}")
        results.append({"id": s["id"], "expected": s["tekst"], "text": text, "wer": round(score, 4),
                        "time_ms": elapsed_ms, "processing_ms": data.get("processing_ms"),
                        "confidence": data.get("confidence")})

    scored = [r for r in results if "wer" in r]
    if not results:
        print(f"Brak nagrań w {directory}. Nagraj zdania według README w tym katalogu.")
        return 1
    summary = {
        "label": args.label,
        "files": len(results),
        "errors": len(results) - len(scored),
        "mean_wer": round(sum(r["wer"] for r in scored) / len(scored), 4) if scored else None,
        "mean_time_ms": round(sum(r["time_ms"] for r in scored) / len(scored)) if scored else None,
    }
    print(f"\nPliki: {summary['files']}, błędy: {summary['errors']}, średni WER: "
          f"{summary['mean_wer']:.1%}, średni czas: {summary['mean_time_ms']} ms" if scored else "\nŻadne nagranie nie zostało rozpoznane.")
    if args.out:
        Path(args.out).write_text(json.dumps({"summary": summary, "results": results}, ensure_ascii=False, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
