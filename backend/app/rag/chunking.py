"""Podział dokumentów na fragmenty do wyszukiwania (zadanie L9-B2).

Zasady:
- Markdown dzielimy po nagłówkach; każdy fragment zna ścieżkę sekcji, np.
  „Jak wybrać słuchawki › Aktywna redukcja szumów”.
- W obrębie sekcji (i w plikach TXT) pakujemy całe akapity, tabele i listy, aż do `size` znaków.
- Akapit dłuższy niż `size` dzielimy na granicy zdań; kolejny fragment zaczyna się od końcówki
  poprzedniego (do `overlap` znaków), żeby zdanie na granicy nie straciło kontekstu.
- Tabelę dłuższą niż `size` dzielimy po wierszach i powtarzamy nagłówek tabeli.
- Rekord JSON (produkt, pytanie z FAQ) to jeden fragment.

    from app.rag.chunking import chunk_documents
    chunks = chunk_documents(load_knowledge(), size=600, overlap=100)
    chunks[0].embedding_text   # tytuł i sekcja + treść: to trafia do modelu wektorowego
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Iterable

from app.rag.loaders import Document

DEFAULT_SIZE = 600
DEFAULT_OVERLAP = 100
SECTION_SEPARATOR = " › "

# Skróty, po których kropka nie kończy zdania.
_ABBREVIATIONS = ("np.", "ok.", "m.in.", "tj.", "tzn.", "itp.", "itd.", "wg", "ul.", "nr", "godz.", "tel.", "ew.", "zł.")


@dataclass(frozen=True)
class Chunk:
    id: str             # "<id dokumentu>#<numer>", stabilny między uruchomieniami
    doc_id: str
    source: str
    title: str
    section: str        # ścieżka nagłówków (Markdown) albo pusty tekst
    text: str
    index: int
    metadata: dict[str, Any] = field(default_factory=dict)

    @property
    def heading(self) -> str:
        return self.section or self.title

    @property
    def embedding_text(self) -> str:
        """Tekst dla modelu wektorowego: nagłówek daje kontekst krótkim fragmentom."""
        return f"{self.heading}\n{self.text}"


# ---------------------------------------------------------------- bloki tekstu


@dataclass
class _Block:
    kind: str     # "paragraph" | "table" | "list"
    text: str


def split_sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[.!?…])\s+(?=[A-ZĄĆĘŁŃÓŚŹŻ0-9„\"(*])", text.strip())
    sentences: list[str] = []
    for part in parts:
        if sentences and sentences[-1].lower().endswith(_ABBREVIATIONS):
            sentences[-1] += " " + part
        else:
            sentences.append(part)
    return [s for s in sentences if s]


def _blocks(text: str) -> list[_Block]:
    """Dzieli tekst na akapity, tabele i listy (bloki oddzielone pustą linią lub zmianą rodzaju)."""
    blocks: list[_Block] = []
    current: list[str] = []
    kind = None

    def flush():
        nonlocal current, kind
        if current:
            joined = "\n".join(current) if kind in ("table", "list") else " ".join(l.strip() for l in current)
            blocks.append(_Block(kind or "paragraph", joined.strip()))
        current, kind = [], None

    for line in text.splitlines():
        stripped = line.strip()
        if not stripped:
            flush()
            continue
        line_kind = "table" if stripped.startswith("|") else "list" if re.match(r"([-*•]|\d+[.)])\s", stripped) else "paragraph"
        if kind is not None and line_kind != kind:
            flush()
        kind = line_kind
        current.append(stripped)
    flush()
    return [b for b in blocks if b.text]


def _split_paragraph(text: str, size: int) -> list[str]:
    pieces, current = [], ""
    for sentence in split_sentences(text):
        if len(sentence) > size:                       # bardzo długie zdanie: tniemy po słowach
            if current:
                pieces.append(current)
                current = ""
            words, line = sentence.split(), ""
            for word in words:
                if line and len(line) + 1 + len(word) > size:
                    pieces.append(line)
                    line = word
                else:
                    line = f"{line} {word}".strip()
            current = line
            continue
        if current and len(current) + 1 + len(sentence) > size:
            pieces.append(current)
            current = sentence
        else:
            current = f"{current} {sentence}".strip()
    if current:
        pieces.append(current)
    return pieces


def _split_table(text: str, size: int) -> list[str]:
    rows = text.splitlines()
    header = rows[:2] if len(rows) > 1 and re.match(r"^\|[\s:|-]+\|$", rows[1]) else rows[:1]
    body = rows[len(header):]
    pieces, current = [], list(header)
    for row in body:
        candidate = "\n".join(current + [row])
        if len(candidate) > size and len(current) > len(header):
            pieces.append("\n".join(current))
            current = list(header) + [row]
        else:
            current.append(row)
    pieces.append("\n".join(current))
    return pieces


def _tail(text: str, overlap: int) -> str:
    """Końcowe zdania tekstu o łącznej długości do `overlap` znaków."""
    if overlap <= 0:
        return ""
    tail: list[str] = []
    for sentence in reversed(split_sentences(text)):
        if sum(len(s) + 1 for s in tail) + len(sentence) > overlap:
            break
        tail.insert(0, sentence)
    return " ".join(tail)


def chunk_text(text: str, size: int = DEFAULT_SIZE, overlap: int = DEFAULT_OVERLAP) -> list[str]:
    """Pakuje bloki w fragmenty do `size` znaków (z nakładką przy dzieleniu akapitów)."""
    pieces: list[str] = []
    current = ""
    for block in _blocks(text):
        parts = [block.text]
        if len(block.text) > size:
            parts = _split_table(block.text, size) if block.kind == "table" else _split_paragraph(block.text, size)
        for i, part in enumerate(parts):
            continued = block.kind == "paragraph" and i > 0
            sep = "\n\n"
            if current and len(current) + len(sep) + len(part) <= size and not continued:
                current = f"{current}{sep}{part}"
                continue
            if current:
                pieces.append(current)
            if continued:
                tail = _tail(parts[i - 1], overlap)
                current = f"{tail} {part}".strip() if tail and len(tail) + 1 + len(part) <= size + overlap else part
            else:
                current = part
    if current:
        pieces.append(current)
    return pieces


# ---------------------------------------------------------------- Markdown


def _markdown_sections(text: str, title: str) -> list[tuple[str, str]]:
    """Zwraca listę (ścieżka nagłówków, treść sekcji). Tytuł dokumentu (# ) nie powtarza się w ścieżce."""
    sections: list[tuple[str, str]] = []
    path: list[tuple[int, str]] = []
    buffer: list[str] = []

    def flush():
        body = "\n".join(buffer).strip()
        if body:
            names = [name for _, name in path] or [title]
            if names[0] != title:
                names.insert(0, title)
            sections.append((SECTION_SEPARATOR.join(names), body))
        buffer.clear()

    for line in text.splitlines():
        match = re.match(r"^(#{1,6})\s+(.*\S)\s*$", line)
        if match:
            flush()
            level, name = len(match.group(1)), match.group(2).strip()
            path = [(lvl, n) for lvl, n in path if lvl < level] + [(level, name)]
            continue
        buffer.append(line)
    flush()
    return sections


# ---------------------------------------------------------------- dokumenty


def chunk_document(doc: Document, size: int = DEFAULT_SIZE, overlap: int = DEFAULT_OVERLAP) -> list[Chunk]:
    if size < 100:
        raise ValueError("Rozmiar fragmentu powinien mieć co najmniej 100 znaków.")
    if doc.format == "md":
        parts = [(section, piece) for section, body in _markdown_sections(doc.text, doc.title)
                 for piece in chunk_text(body, size, overlap)]
    elif doc.format == "json" and len(doc.text) <= 2 * size:
        parts = [("", doc.text)]
    else:
        parts = [("", piece) for piece in chunk_text(doc.text, size, overlap)]
    return [Chunk(id=f"{doc.id}#{i}", doc_id=doc.id, source=doc.source, title=doc.title, section=section,
                  text=text, index=i, metadata=dict(doc.metadata))
            for i, (section, text) in enumerate(parts)]


def chunk_documents(docs: Iterable[Document], size: int = DEFAULT_SIZE, overlap: int = DEFAULT_OVERLAP) -> list[Chunk]:
    return [chunk for doc in docs for chunk in chunk_document(doc, size, overlap)]


def stats(chunks: list[Chunk]) -> dict[str, float]:
    lengths = [len(c.text) for c in chunks]
    return {
        "chunks": len(chunks),
        "documents": len({c.doc_id for c in chunks}),
        "mean_chars": round(sum(lengths) / len(lengths), 1) if lengths else 0,
        "max_chars": max(lengths, default=0),
    }
