import json

import pytest

from app.rag.loaders import (KNOWLEDGE_DIR, LoaderError, load_directory, load_json, load_knowledge, load_markdown,
                             load_txt)


def test_real_knowledge_base_loads_all_formats():
    docs = load_knowledge()
    formats = {d.format for d in docs}
    assert formats == {"md", "txt", "json"}
    sources = {d.source for d in docs}
    assert {"poradniki/sluchawki.md", "sklep/zwroty.txt", "slownik.md", "faq.json", "data/products.json"} <= sources
    assert sum(d.metadata.get("kind") == "product" for d in docs) == 60
    assert len({d.id for d in docs}) == len(docs)


def test_markdown_title_from_first_heading(tmp_path):
    path = tmp_path / "poradnik.md"
    path.write_text("# Tytuł poradnika\n\n## Sekcja\n\nTreść.", encoding="utf-8")
    doc = load_markdown(path, tmp_path)
    assert doc.title == "Tytuł poradnika" and doc.source == "poradnik.md" and doc.id == "poradnik"


def test_txt_first_short_line_is_title(tmp_path):
    path = tmp_path / "sklep" / "dostawa.txt"
    path.parent.mkdir()
    path.write_text("Dostawa\n\nKurier jedzie dwa dni.", encoding="utf-8")
    doc = load_txt(path, tmp_path)
    assert doc.title == "Dostawa" and doc.text == "Kurier jedzie dwa dni." and doc.id == "sklep/dostawa"
    assert doc.metadata["kind"] == "policy"


def test_txt_without_title_line_uses_file_name(tmp_path):
    path = tmp_path / "zasady-zwrotow.txt"
    path.write_text("To jest pierwsze zdanie z kropką.\nDrugie.", encoding="utf-8")
    assert load_txt(path, tmp_path).title == "Zasady zwrotow"


def test_utf8_bom_and_windows_newlines(tmp_path):
    path = tmp_path / "a.txt"
    path.write_bytes("﻿Tytuł\r\n\r\nTreść ąę.".encode("utf-8"))
    doc = load_txt(path, tmp_path)
    assert doc.title == "Tytuł" and doc.text == "Treść ąę."


def test_products_become_one_document_each():
    docs = load_json(KNOWLEDGE_DIR.parent / "data" / "products.json", KNOWLEDGE_DIR.parent, prefix="produkty")
    h3 = next(d for d in docs if d.metadata["product_id"] == "s1")
    assert h3.id == "produkty/s1" and h3.title == "Nordtone H3"
    assert "Cena: 189 zł." in h3.text and "bez aktywnej redukcji szumów" in h3.text
    shoe = next(d for d in docs if d.metadata["product_id"] == "b1")
    assert "Dostępne rozmiary: od 39 do 46." in shoe.text


def test_faq_records(tmp_path):
    path = tmp_path / "faq.json"
    path.write_text(json.dumps({"pytania": [{"pytanie": "Czy?", "odpowiedz": "Tak.", "kategoria": "sklep"}]}), encoding="utf-8")
    (doc,) = load_json(path, tmp_path)
    assert doc.text == "Czy? Tak." and doc.metadata == {"kind": "faq", "category": "sklep"} and doc.id == "faq/1"


def test_generic_json_list(tmp_path):
    path = tmp_path / "inne.json"
    path.write_text(json.dumps([{"title": "Rekord", "opis": "Coś", "liczba": 3}]), encoding="utf-8")
    (doc,) = load_json(path, tmp_path)
    assert doc.title == "Rekord" and doc.text == "opis: Coś liczba: 3"


def test_invalid_json_is_reported(tmp_path):
    path = tmp_path / "zly.json"
    path.write_text("{nie json", encoding="utf-8")
    with pytest.raises(LoaderError, match="niepoprawny JSON"):
        load_json(path, tmp_path)


def test_directory_skips_hidden_drafts_unknown_and_empty(tmp_path):
    (tmp_path / "a.md").write_text("# A\n\nTreść.", encoding="utf-8")
    (tmp_path / "_szkic.md").write_text("# Szkic\n\nNie ładować.", encoding="utf-8")
    (tmp_path / ".ukryty.txt").write_text("x", encoding="utf-8")
    (tmp_path / "obraz.png").write_bytes(b"\x89PNG")
    (tmp_path / "pusty.txt").write_text("   ", encoding="utf-8")
    assert [d.id for d in load_directory(tmp_path)] == ["a"]


def test_missing_directory():
    with pytest.raises(LoaderError):
        load_directory(KNOWLEDGE_DIR / "nie-ma")
