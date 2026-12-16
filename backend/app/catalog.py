"""Katalog produktów i opis kategorii (zadanie L8-B1).

Dane leżą w backend/data/products.json i backend/data/categories.json. Moduł je wczytuje,
sprawdza modelami Pydantic (także powiązania między plikami) i udostępnia funkcje pomocnicze
dla menedżera dialogu i rekomendera.

    from app.catalog import ANY, load_catalog, missing_requirements

    catalog = load_catalog()
    catalog.category("sluchawki").attributes["typ"].question   # 'Wolisz słuchawki douszne czy nauszne?'
    missing_requirements({"category": "sluchawki", "budget_max": 200, "attributes": {}}, catalog)
    # ['typ', 'lacznosc']

Wymagania (`requirements`) mają kształt z kontraktu API:
    {"category": "buty", "budget_max": 400, "attributes": {"przeznaczenie": "do biegania", "rozmiar": 42}}
Wartość "dowolny" (stała ANY) oznacza, że użytkownikowi jest to obojętne.
"""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Any, Literal, Mapping, Union

from pydantic import BaseModel, Field, model_validator

DATA_DIR = Path(__file__).resolve().parents[1] / "data"
ANY = "dowolny"
BUDGET = "budget_max"

Value = Union[str, int, float]


class AttributeDef(BaseModel):
    label: str
    type: Literal["enum", "number", "size"]
    required: bool = False
    values: list[Value] | None = None       # dozwolone wartości (enum)
    min: float | None = None                # zakres (number, size)
    max: float | None = None
    unit: str | None = None                 # "cale", "GB"
    match: Literal["exact", "min", "nearest"] = "exact"  # jak porównać preferencję liczbową
    question: str | None = None
    suggestions: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def _check(self):
        if self.type == "enum" and not self.values:
            raise ValueError(f"atrybut {self.label}: typ enum wymaga listy values")
        if self.type in ("number", "size") and (self.min is None or self.max is None):
            raise ValueError(f"atrybut {self.label}: typ {self.type} wymaga min i max")
        return self

    def accepts(self, value: Value) -> bool:
        if value == ANY:
            return True
        if self.type == "enum":
            return isinstance(value, str) and value.lower() in {str(v).lower() for v in self.values or []}
        try:
            number = float(value)
        except (TypeError, ValueError):
            return False
        return self.min <= number <= self.max


class BudgetDef(BaseModel):
    required: bool = True
    question: str
    suggestions: list[str] = Field(default_factory=list)


class CategoryDef(BaseModel):
    id: str
    label: str        # w zdaniu: „szukamy: słuchawki”
    title: str        # nagłówek: „Słuchawki”
    attributes: dict[str, AttributeDef]
    budget: BudgetDef

    @property
    def required(self) -> list[str]:
        names = [name for name, a in self.attributes.items() if a.required]
        return names + ([BUDGET] if self.budget.required else [])

    def question(self, name: str) -> str | None:
        return self.budget.question if name == BUDGET else self.attributes[name].question

    def suggestions(self, name: str) -> list[str]:
        return self.budget.suggestions if name == BUDGET else self.attributes[name].suggestions


class SizeRange(BaseModel):
    min: int
    max: int

    @model_validator(mode="after")
    def _order(self):
        if self.min > self.max:
            raise ValueError("rozmiar min większy niż max")
        return self

    def contains(self, size: float) -> bool:
        return self.min <= size <= self.max


class Product(BaseModel):
    id: str
    category: str
    name: str
    price: int = Field(gt=0)
    rating: float = Field(ge=0, le=5)
    attributes: dict[str, Value]
    sizes: SizeRange | None = None
    features: list[str] = Field(default_factory=list)
    description: str
    image: str | None = None


class Catalog(BaseModel):
    categories: dict[str, CategoryDef]
    products: list[Product]

    @model_validator(mode="after")
    def _cross_check(self):
        ids = set()
        for p in self.products:
            if p.id in ids:
                raise ValueError(f"powtórzony id produktu: {p.id}")
            ids.add(p.id)
            cat = self.categories.get(p.category)
            if cat is None:
                raise ValueError(f"{p.id}: nieznana kategoria {p.category}")
            for name, value in p.attributes.items():
                attr = cat.attributes.get(name)
                if attr is None:
                    raise ValueError(f"{p.id}: atrybut {name} nie istnieje w kategorii {p.category}")
                if attr.type == "size":
                    raise ValueError(f"{p.id}: rozmiar podaje się w polu sizes, nie w attributes")
                if value == ANY or not attr.accepts(value):
                    raise ValueError(f"{p.id}: niedozwolona wartość {name}={value!r}")
            for name, attr in cat.attributes.items():
                if attr.type == "size":
                    if attr.required and p.sizes is None:
                        raise ValueError(f"{p.id}: brak zakresu rozmiarów")
                elif attr.required and name not in p.attributes:
                    raise ValueError(f"{p.id}: brak wymaganego atrybutu {name}")
        return self

    def category(self, category_id: str) -> CategoryDef:
        try:
            return self.categories[category_id]
        except KeyError:
            raise KeyError(f"Nieznana kategoria: {category_id}") from None

    def products_in(self, category_id: str) -> list[Product]:
        return [p for p in self.products if p.category == category_id]

    def get(self, product_id: str) -> Product | None:
        return next((p for p in self.products if p.id == product_id), None)


def _read_json(path: Path) -> Any:
    import json

    return json.loads(path.read_text(encoding="utf-8"))


@lru_cache(maxsize=4)
def load_catalog(data_dir: str | Path = DATA_DIR) -> Catalog:
    data_dir = Path(data_dir)
    raw_categories = _read_json(data_dir / "categories.json")["categories"]
    categories = {cid: CategoryDef(id=cid, **body) for cid, body in raw_categories.items()}
    products = _read_json(data_dir / "products.json")["products"]
    return Catalog(categories=categories, products=products)


# ---------------------------------------------------------------- wymagania


def read_requirements(requirements: Any) -> tuple[str | None, float | None, dict[str, Any]]:
    """Przyjmuje słownik albo model Pydantic z polami category, budget_max, attributes."""
    if isinstance(requirements, Mapping):
        get = requirements.get
    else:
        def get(key, default=None):
            return getattr(requirements, key, default)
    attributes = get("attributes") or {}
    if not isinstance(attributes, Mapping):
        attributes = dict(attributes)
    return get("category"), get(BUDGET), dict(attributes)


def missing_requirements(requirements: Any, catalog: Catalog | None = None) -> list[str]:
    """Wymagane parametry kategorii, których jeszcze nie znamy (budżet jako 'budget_max').

    Parametr ustawiony na ANY („nie wiem”) uznajemy za znany. Bez kategorii zwraca ['category'].
    """
    catalog = catalog or load_catalog()
    category, budget, attributes = read_requirements(requirements)
    if not category:
        return ["category"]
    cat = catalog.category(category)
    missing = []
    for name in cat.required:
        value = budget if name == BUDGET else attributes.get(name)
        if value is None or value == "":
            missing.append(name)
    return missing
