"""Ocena bazy wiedzy i wyszukiwania (część zadania L9-AB1).

Dwa tryby:

1. Bez backendu – lekki wyszukiwacz leksykalny BM25 na fragmentach z chunking.py. Pokazuje, czy
   dokumenty pokrywają pytania i jak rozmiar fragmentu wpływa na trafność. To punkt odniesienia
   dla wyszukiwania wektorowego (L9-A1):
       python scripts/eval_rag.py --sizes 300 600 1000

2. Przez API – każde pytanie trafia do POST /api/chat w nowej sesji; liczymy trafienia
   w polu sources i sprawdzamy reakcję na pytania bez odpowiedzi w bazie:
       python scripts/eval_rag.py --url http://localhost:8000 --out wyniki-rag.json
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
import unicodedata
import urllib.request
import uuid
from collections import Counter
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))

from app.rag.chunking import Chunk, chunk_documents, stats  # noqa: E402
from app.rag.loaders import load_knowledge  # noqa: E402

CASES_FILE = BACKEND / "tests" / "data" / "rag_cases.json"
NO_INFO_PATTERNS = ("nie mam", "nie zawiera", "brak informacji", "nie znalazłem", "nie wiem")
STOPWORDS = {"i", "w", "na", "do", "z", "o", "się", "czy", "jak", "jaki", "jakie", "jest", "to", "co", "ile",
             "mam", "mogę", "po", "od", "dla", "a", "że", "nie", "ma", "są", "który", "która", "kiedy", "trzeba"}


# ---------------------------------------------------------------- BM25


def tokens(text: str) -> list[str]:
    """Małe litery i obcięcie do 5 znaków: prosty sposób na polską odmianę („zwrotu” = „zwrot”)."""
    text = unicodedata.normalize("NFC", text.lower())
    return [w[:5] for w in re.findall(r"\w+", text) if w not in STOPWORDS and len(w) > 1]


class BM25:
    def __init__(self, chunks: list[Chunk], k1: float = 1.4, b: float = 0.75):
        self.chunks = chunks
        self.docs = [tokens(c.embedding_text) for c in chunks]
        self.k1, self.b = k1, b
        self.avg = sum(map(len, self.docs)) / max(1, len(self.docs))
        df = Counter(t for doc in self.docs for t in set(doc))
        n = len(self.docs)
        self.idf = {t: math.log(1 + (n - f + 0.5) / (f + 0.5)) for t, f in df.items()}
        self.tf = [Counter(doc) for doc in self.docs]

    def search(self, query: str, k: int = 3) -> list[tuple[Chunk, float]]:
        q = tokens(query)
        scores = []
        for i, tf in enumerate(self.tf):
            length = len(self.docs[i])
            s = 0.0
            for t in q:
                if t in tf:
                    f = tf[t]
                    s += self.idf[t] * f * (self.k1 + 1) / (f + self.k1 * (1 - self.b + self.b * length / self.avg))
            scores.append((s, i))
        scores.sort(key=lambda x: (-x[0], x[1]))
        return [(self.chunks[i], s) for s, i in scores[:k] if s > 0]


# ---------------------------------------------------------------- miary


def is_hit(source: str, section: str, case: dict) -> bool:
    if not any(source.endswith(expected) for expected in case["zrodla"]):
        return False
    wanted = case.get("sekcja")
    return not wanted or wanted.lower() in section.lower() or source.endswith((".json", ".txt")) or "slownik" in source


def rank_of_first_hit(results: list[tuple[str, str]], case: dict) -> int | None:
    for rank, (source, section) in enumerate(results, 1):
        if is_hit(source, section, case):
            return rank
    return None


def summarize(ranks: list[int | None], k: int = 3) -> dict:
    n = len(ranks)
    return {
        f"hit@{k}": round(sum(1 for r in ranks if r is not None and r <= k) / n, 3) if n else None,
        "mrr": round(sum(1 / r for r in ranks if r) / n, 3) if n else None,
    }


# ---------------------------------------------------------------- tryby


def evaluate_baseline(cases: list[dict], sizes: list[int], overlap: int, k: int = 3) -> list[dict]:
    docs = load_knowledge()
    out = []
    for size in sizes:
        chunks = chunk_documents(docs, size=size, overlap=overlap)
        bm25 = BM25(chunks)
        ranks, details = [], []
        for case in cases:
            found = bm25.search(case["pytanie"], k)
            if case["odpowiedz"]:
                rank = rank_of_first_hit([(c.source, c.section) for c, _ in found], case)
                ranks.append(rank)
                details.append({"id": case["id"], "rank": rank, "top": [c.id for c, _ in found]})
            else:
                details.append({"id": case["id"], "top_score": round(found[0][1], 2) if found else 0.0})
        out.append({"size": size, "overlap": overlap, **stats(chunks), **summarize(ranks, k), "details": details})
    return out


def post_chat(base: str, message: str, timeout: float) -> dict:
    body = json.dumps({"session_id": f"eval-{uuid.uuid4().hex[:8]}", "message": message}).encode()
    req = urllib.request.Request(base.rstrip("/") + "/api/chat", data=body, method="POST",
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as res:
        return json.loads(res.read())


def evaluate_api(cases: list[dict], url: str, timeout: float, k: int = 3) -> dict:
    ranks, details, refused, hallucinated = [], [], 0, 0
    for case in cases:
        data = post_chat(url, case["pytanie"], timeout)
        sources = [(s.get("path") or s.get("source") or "", s.get("section") or "") for s in data.get("sources", [])][:k]
        reply = data.get("reply", "")
        says_no_info = any(p in reply.lower() for p in NO_INFO_PATTERNS)
        row = {"id": case["id"], "state": data.get("state"), "sources": sources, "reply": reply}
        if case["odpowiedz"]:
            row["rank"] = rank_of_first_hit(sources, case)
            ranks.append(row["rank"])
        else:
            row["says_no_info"] = says_no_info
            refused += says_no_info
            hallucinated += not says_no_info
        details.append(row)
    unanswerable = sum(1 for c in cases if not c["odpowiedz"])
    return {**summarize(ranks, k), "no_info_correct": f"{refused}/{unanswerable}",
            "possible_hallucinations": hallucinated, "details": details}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--url", help="adres backendu; bez niego działa tryb BM25")
    parser.add_argument("--sizes", type=int, nargs="+", default=[300, 600, 1000])
    parser.add_argument("--overlap", type=int, default=100)
    parser.add_argument("--timeout", type=float, default=120)
    parser.add_argument("--out", help="plik JSON z wynikami")
    args = parser.parse_args(argv)

    cases = json.loads(CASES_FILE.read_text(encoding="utf-8"))["pytania"]
    if args.url:
        result = evaluate_api(cases, args.url, args.timeout)
        print(f"hit@3: {result['hit@3']:.0%}, MRR: {result['mrr']:.2f}, "
              f"poprawne „nie mam informacji”: {result['no_info_correct']}")
    else:
        result = evaluate_baseline(cases, args.sizes, args.overlap)
        print(f"{'rozmiar':>8} {'fragmenty':>10} {'średnio znaków':>15} {'hit@3':>7} {'MRR':>6}")
        for row in result:
            print(f"{row['size']:>8} {row['chunks']:>10} {row['mean_chars']:>15} {row['hit@3']:>7.0%} {row['mrr']:>6.2f}")
    if args.out:
        Path(args.out).write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
