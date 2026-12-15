import re

import pytest

from app.rag.chunking import chunk_document, chunk_documents, chunk_text, split_sentences, stats
from app.rag.loaders import Document, load_knowledge


def words(text):
    return re.findall(r"\w+", text.lower())


def md(text, title="Poradnik"):
    return Document(id="p", source="p.md", title=title, text=text, format="md")


def test_markdown_sections_have_heading_path():
    doc = md("# Poradnik\n\n## Douszne\n\nKrótko.\n\n### Wkładki\n\nO wkładkach.\n\n## Nauszne\n\nDłużej.")
    chunks = chunk_document(doc)
    assert [(c.section, c.text) for c in chunks] == [
        ("Poradnik › Douszne", "Krótko."),
        ("Poradnik › Douszne › Wkładki", "O wkładkach."),
        ("Poradnik › Nauszne", "Dłużej."),
    ]
    assert [c.id for c in chunks] == ["p#0", "p#1", "p#2"]
    assert chunks[1].embedding_text.startswith("Poradnik › Douszne › Wkładki\n")


def test_short_paragraphs_are_packed_together():
    text = "\n\n".join(f"Akapit numer {i}." for i in range(5))
    assert chunk_text(text, size=200) == ["\n\n".join(f"Akapit numer {i}." for i in range(5))]


def test_long_paragraph_split_at_sentences_with_overlap():
    sentences = [f"To jest zdanie numer {i} o słuchawkach i baterii." for i in range(30)]
    pieces = chunk_text(" ".join(sentences), size=300, overlap=100)
    assert len(pieces) > 3
    assert all(len(p) <= 400 for p in pieces)
    for prev, nxt in zip(pieces, pieces[1:]):
        last_sentence = split_sentences(prev)[-1]
        # kolejny fragment zaczyna się od końcówki poprzedniego (najwyżej 100 znaków nakładki)
        assert last_sentence in nxt[:100 + len(last_sentence)]
        assert not nxt.startswith(split_sentences(prev)[0])


def test_no_overlap_when_disabled():
    text = " ".join(f"Zdanie {i} ma kilka słów treści." for i in range(30))
    pieces = chunk_text(text, size=200, overlap=0)
    assert sum(len(words(p)) for p in pieces) == len(words(text))


def test_table_split_repeats_header():
    rows = "\n".join(f"| {20 + i},0 cm | {30 + i} |" for i in range(30))
    table = "| Długość | Rozmiar |\n|---|---|\n" + rows
    pieces = chunk_text(table, size=200)
    assert len(pieces) > 1
    assert all(p.startswith("| Długość | Rozmiar |\n|---|---|") for p in pieces)
    body_rows = [line for p in pieces for line in p.splitlines()[2:]]
    assert body_rows == rows.splitlines()


def test_abbreviations_do_not_end_sentences():
    assert split_sentences("Weź np. Nordtone H3. Albo inne.") == ["Weź np. Nordtone H3.", "Albo inne."]


def test_json_record_is_single_chunk():
    doc = Document(id="produkty/s1", source="data/products.json", title="Nordtone H3",
                   text="Opis produktu. " * 20, format="json", metadata={"kind": "product"})
    (chunk,) = chunk_document(doc)
    assert chunk.metadata["kind"] == "product" and chunk.section == ""


def test_too_small_size_is_rejected():
    with pytest.raises(ValueError):
        chunk_document(md("# A\n\nB."), size=50)


@pytest.mark.parametrize("size", [300, 600, 1000])
def test_real_knowledge_base_keeps_all_text(size):
    docs = load_knowledge()
    chunks = chunk_documents(docs, size=size, overlap=0)
    for doc in docs:
        doc_words = [w for line in doc.text.splitlines() if not line.startswith("#") for w in words(line)]
        chunk_words = [w for c in chunks if c.doc_id == doc.id for w in words(c.text)]
        assert chunk_words == doc_words, doc.id
    assert max(len(c.text) for c in chunks if c.metadata.get("kind") != "product" and c.source.endswith((".md", ".txt"))) <= size
    assert stats(chunks)["max_chars"] <= 2 * size  # rekord JSON zostaje w całości, jeśli ma do 2 × size


def test_chunking_is_deterministic():
    docs = load_knowledge()
    assert [c.id for c in chunk_documents(docs)] == [c.id for c in chunk_documents(docs)]
