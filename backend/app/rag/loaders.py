"""Odczyt dokumentów bazy wiedzy (zadanie L9-B2).

Obsługiwane formaty:
  .md   – Markdown; tytuł z pierwszego nagłówka „# ”, podział na sekcje robi chunking.py,
  .txt  – zwykły tekst; pierwsza krótka linia bez kropki na końcu jest tytułem,
  .json – lista rekordów: produkty z katalogu (klucz "products"), pytania i odpowiedzi
          (klucz "pytania") albo dowolna lista obiektów; każdy rekord to osobny dokument.

Pliki i katalogi zaczynające się od „.” lub „_” są pomijane (np. notatki robocze).

    from app.rag.loaders import load_knowledge
    documents = load_knowledge()          # backend/knowledge + backend/data/products.json
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable

BACKEND_DIR = Path(__file__).resolve().parents[2]
KNOWLEDGE_DIR = BACKEND_DIR / "knowledge"
PRODUCTS_FILE = BACKEND_DIR / "data" / "products.json"
SUPPORTED = (".md", ".txt", ".json")


@dataclass(frozen=True)
class Document:
    id: str                    # stabilny identyfikator, np. "sklep/zwroty" albo "produkty/s1"
    source: str                # ścieżka pliku względem katalogu bazy, z rozszerzeniem
    title: str
    text: str
    format: str                # "md" | "txt" | "json"
    metadata: dict[str, Any] = field(default_factory=dict)


class LoaderError(ValueError):
    pass


def _read(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8-sig").replace("\r\n", "\n")
    except UnicodeDecodeError as err:
        raise LoaderError(f"{path.name}: plik nie jest zapisany w UTF-8") from err


def _relative(path: Path, root: Path | None) -> str:
    try:
        return path.resolve().relative_to(root.resolve()).as_posix() if root else path.name
    except ValueError:
        return path.name


def _doc_id(source: str) -> str:
    return source.rsplit(".", 1)[0]


def _title_from_name(path: Path) -> str:
    return path.stem.replace("-", " ").replace("_", " ").capitalize()


# ---------------------------------------------------------------- formaty


def load_markdown(path: Path, root: Path | None = None) -> Document | None:
    text = _read(path).strip()
    if not text:
        return None
    title = next((line[2:].strip() for line in text.splitlines() if line.startswith("# ")), _title_from_name(path))
    source = _relative(path, root)
    return Document(id=_doc_id(source), source=source, title=title, text=text, format="md",
                    metadata={"kind": "guide" if "poradnik" in source else "article"})


def load_txt(path: Path, root: Path | None = None) -> Document | None:
    text = _read(path).strip()
    if not text:
        return None
    lines = text.splitlines()
    first = lines[0].strip()
    if len(first) <= 80 and not first.endswith((".", "!", "?", ":")):
        title, body = first, "\n".join(lines[1:]).strip()
    else:
        title, body = _title_from_name(path), text
    source = _relative(path, root)
    return Document(id=_doc_id(source), source=source, title=title, text=body, format="txt",
                    metadata={"kind": "policy" if "sklep" in source else "article"})


def _product_text(item: dict) -> str:
    attrs = item.get("attributes", {})
    parts = [item.get("description", "").strip()]
    if attrs:
        shown = []
        for key, value in attrs.items():
            if key == "ekran":
                shown.append(f"ekran {str(value).replace('.', ',')} cala")
            elif key == "ram":
                shown.append(f"{value} GB RAM")
            elif key == "redukcja_szumow":
                shown.append("z aktywną redukcją szumów" if value == "tak" else "bez aktywnej redukcji szumów")
            else:
                shown.append(str(value))
        parts.append("Parametry: " + ", ".join(shown) + ".")
    if item.get("sizes"):
        parts.append(f"Dostępne rozmiary: od {item['sizes']['min']} do {item['sizes']['max']}.")
    if item.get("features"):
        parts.append("Cechy: " + ", ".join(item["features"]) + ".")
    if "price" in item:
        parts.append(f"Cena: {item['price']} zł.")
    if "rating" in item:
        parts.append(f"Ocena klientów: {str(item['rating']).replace('.', ',')} na 5.")
    return " ".join(p for p in parts if p)


def _records(data: Any) -> tuple[str, list]:
    if isinstance(data, list):
        return "items", data
    if isinstance(data, dict):
        for key in ("products", "pytania", "items"):
            if isinstance(data.get(key), list):
                return key, data[key]
        lists = [(k, v) for k, v in data.items() if isinstance(v, list)]
        if len(lists) == 1:
            return lists[0]
    raise LoaderError("plik JSON nie zawiera listy rekordów")


def load_json(path: Path, root: Path | None = None, *, prefix: str | None = None) -> list[Document]:
    try:
        data = json.loads(_read(path))
    except json.JSONDecodeError as err:
        raise LoaderError(f"{path.name}: niepoprawny JSON ({err.msg}, wiersz {err.lineno})") from err
    kind, records = _records(data)
    source = _relative(path, root)
    base = prefix or _doc_id(source)
    docs = []
    for i, item in enumerate(records, 1):
        if not isinstance(item, dict):
            continue
        if kind == "products":
            title = item.get("name", f"Produkt {i}")
            text = _product_text(item)
            meta = {"kind": "product", "product_id": item.get("id"), "category": item.get("category")}
            doc_id = f"{base}/{item.get('id', i)}"
        elif kind == "pytania":
            title = item.get("pytanie", f"Pytanie {i}")
            text = f"{item.get('pytanie', '')} {item.get('odpowiedz', '')}".strip()
            meta = {"kind": "faq", "category": item.get("kategoria")}
            doc_id = f"{base}/{i}"
        else:
            title = str(item.get("title") or item.get("name") or f"Rekord {i}")
            text = " ".join(f"{k}: {v}" for k, v in item.items() if isinstance(v, (str, int, float)) and k not in ("title", "name"))
            meta = {"kind": "record"}
            doc_id = f"{base}/{i}"
        if text:
            docs.append(Document(id=doc_id, source=source, title=title, text=text, format="json", metadata=meta))
    return docs


# ---------------------------------------------------------------- katalogi


def _visible(path: Path, root: Path) -> bool:
    parts = path.relative_to(root).parts
    return not any(p.startswith((".", "_")) for p in parts)


def load_file(path: Path, root: Path | None = None) -> list[Document]:
    suffix = path.suffix.lower()
    if suffix == ".md":
        doc = load_markdown(path, root)
        return [doc] if doc else []
    if suffix == ".txt":
        doc = load_txt(path, root)
        return [doc] if doc else []
    if suffix == ".json":
        return load_json(path, root)
    return []


def load_directory(root: Path) -> list[Document]:
    root = Path(root)
    if not root.is_dir():
        raise LoaderError(f"Katalog bazy wiedzy nie istnieje: {root}")
    files = sorted(p for p in root.rglob("*") if p.is_file() and p.suffix.lower() in SUPPORTED and _visible(p, root))
    docs: list[Document] = []
    for path in files:
        docs.extend(load_file(path, root))
    return docs


def load_knowledge(knowledge_dir: Path = KNOWLEDGE_DIR, extra_files: Iterable[Path] = (PRODUCTS_FILE,)) -> list[Document]:
    """Cała baza wiedzy: katalog z dokumentami i opisy produktów z katalogu sklepu."""
    docs = load_directory(knowledge_dir)
    for path in extra_files:
        path = Path(path)
        if path.exists():
            docs.extend(load_json(path, BACKEND_DIR, prefix="produkty") if path.suffix == ".json" else load_file(path, BACKEND_DIR))
    ids = [d.id for d in docs]
    duplicates = {i for i in ids if ids.count(i) > 1}
    if duplicates:
        raise LoaderError(f"Powtórzone identyfikatory dokumentów: {sorted(duplicates)}")
    return docs
