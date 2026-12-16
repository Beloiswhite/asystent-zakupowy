"""Wybór produktów pasujących do wymagań (zadanie L8-B2).

Rekomender jest deterministyczny: dla tych samych wymagań zawsze zwraca te same produkty
w tej samej kolejności. Model językowy nie wybiera produktów, tylko opisuje to, co zwróci
ta funkcja (zasada „model rozmawia, kod liczy”).

    from app.recommender import recommend

    result = recommend({"category": "sluchawki", "budget_max": 200,
                        "attributes": {"typ": "nauszne", "lacznosc": "bezprzewodowe", "kolor": "czarny"}})
    result.products      # do 3 produktów w formacie kontraktu API (pole products w /api/chat)
    result.nearest       # przy braku wyników: najtańszy produkt spełniający wszystko poza budżetem
    result.blocking      # przy braku wyników: parametry, których zmiana dałaby wyniki

Etapy:
1. Filtry twarde: kategoria, budżet, wymagane parametry (w tym rozmiar w zakresie produktu).
2. Punktacja: ocena produktu + preferencje opcjonalne (kolor, redukcja szumów, ekran, RAM)
   + wykorzystanie budżetu (w ramach budżetu lepszy sprzęt jest lepszy).
3. Top 3; przy remisie tańszy produkt, potem id.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from app.catalog import ANY, BUDGET, Catalog, CategoryDef, Product, load_catalog, read_requirements

TOP_K = 3

# Wagi punktacji: ocena produktu (0–5) jest bazą, preferencje dodają punkty.
WEIGHT_ENUM_PREFERENCE = 2.0
WEIGHT_NUMBER_PREFERENCE = 1.5
WEIGHT_BUDGET_USE = 0.8
SCREEN_TOLERANCE = 0.7   # różnica w calach, przy której ekran uznajemy za „taki jak chcesz”


@dataclass
class Recommendation:
    products: list[dict] = field(default_factory=list)
    nearest: dict | None = None            # najtańszy produkt pasujący poza budżetem
    suggested_budget: int | None = None    # budżet, przy którym pojawi się `nearest`
    blocking: list[str] = field(default_factory=list)  # parametry, które wykluczają wszystkie produkty

    @property
    def found(self) -> bool:
        return bool(self.products)

    def to_dict(self) -> dict:
        return {"products": self.products, "nearest": self.nearest,
                "suggested_budget": self.suggested_budget, "blocking": self.blocking}


# ---------------------------------------------------------------- formatowanie


def format_price(value: float) -> str:
    whole = f"{int(round(value)):,}".replace(",", " ")
    return f"{whole} zł"


def format_number(value: float) -> str:
    return (f"{value:.1f}".rstrip("0").rstrip(".")).replace(".", ",")


def screen_label(inches: float) -> str:
    """15.6 -> '15,6 cala', 14 -> '14 cali' (ułamki biorą dopełniacz liczby pojedynczej)."""
    return f"{format_number(inches)} {'cala' if inches % 1 else 'cali'}"


def display_value(name: str, value: Any, category: CategoryDef) -> str:
    attr = category.attributes.get(name)
    if attr is not None and attr.type == "number":
        if attr.unit == "cale":
            return screen_label(float(value))
        if attr.unit == "GB":
            return f"{format_number(float(value))} GB RAM"
    if name == "redukcja_szumow":
        return "z redukcją szumów" if value == "tak" else "bez redukcji szumów"
    return str(value)


# ---------------------------------------------------------------- dopasowanie


def _is_set(value: Any) -> bool:
    return value is not None and value != "" and value != ANY


def _required_ok(product: Product, category: CategoryDef, attributes: dict) -> bool:
    for name, attr in category.attributes.items():
        if not attr.required:
            continue
        wanted = attributes.get(name)
        if not _is_set(wanted):
            continue
        if attr.type == "size":
            try:
                if product.sizes is None or not product.sizes.contains(float(wanted)):
                    return False
            except (TypeError, ValueError):
                return False
        elif attr.type == "number":
            if float(product.attributes.get(name, -1)) != float(wanted):
                return False
        elif str(product.attributes.get(name, "")).lower() != str(wanted).lower():
            return False
    return True


def matches(product: Product, category: CategoryDef, budget: Any, attributes: dict, *, ignore_budget: bool = False) -> bool:
    if product.category != category.id:
        return False
    if not ignore_budget and _is_set(budget) and product.price > float(budget):
        return False
    return _required_ok(product, category, attributes)


def _number_preference(attr, have: float, wanted: float) -> bool:
    if attr.match == "min":
        return have >= wanted
    if attr.match == "nearest":
        return abs(have - wanted) <= SCREEN_TOLERANCE
    return have == wanted


def score(product: Product, category: CategoryDef, budget: Any, attributes: dict) -> float:
    points = product.rating
    for name, attr in category.attributes.items():
        wanted = attributes.get(name)
        if attr.required or not _is_set(wanted) or name not in product.attributes:
            continue
        have = product.attributes[name]
        if attr.type == "enum" and str(have).lower() == str(wanted).lower():
            points += WEIGHT_ENUM_PREFERENCE
        elif attr.type == "number" and _number_preference(attr, float(have), float(wanted)):
            points += WEIGHT_NUMBER_PREFERENCE
    if _is_set(budget):
        points += WEIGHT_BUDGET_USE * (product.price / float(budget))
    return points


def reasons(product: Product, category: CategoryDef, budget: Any, attributes: dict) -> list[str]:
    """Uzasadnienie w punktach: budżet, spełnione i niespełnione preferencje, najważniejsza cecha."""
    out = []
    if _is_set(budget):
        left = float(budget) - product.price
        out.append(f"{format_price(left)} poniżej budżetu" if left > 0 else "dokładnie w budżecie")
    for name, attr in category.attributes.items():
        wanted = attributes.get(name)
        if attr.required or not _is_set(wanted) or name not in product.attributes:
            continue
        have = product.attributes[name]
        if attr.type == "enum":
            if str(have).lower() == str(wanted).lower():
                out.append(f"ma wybrany kolor ({have})" if name == "kolor" else display_value(name, have, category))
            elif name == "kolor":
                out.append(f"jest w kolorze {have}, a nie {wanted}")
            else:
                out.append(display_value(name, have, category))
        elif attr.type == "number":
            label = display_value(name, have, category)
            ok = _number_preference(attr, float(have), float(wanted))
            out.append(label if ok else f"{label} zamiast {display_value(name, wanted, category)}")
    if product.features:
        out.append(product.features[0])
    return out


def reason_sentence(points: list[str]) -> str:
    if not points:
        return ""
    text = ", ".join(points)
    return text[0].upper() + text[1:] + "."


def public_product(product: Product, category: CategoryDef, budget: Any = None, attributes: dict | None = None) -> dict:
    """Produkt w formacie kontraktu API (pole products / selected_product w /api/chat)."""
    attributes = attributes or {}
    shown = {name: display_value(name, value, category) for name, value in product.attributes.items()}
    if product.sizes is not None:
        shown["rozmiar"] = f"{product.sizes.min}–{product.sizes.max}"
    points = reasons(product, category, budget, attributes)
    return {
        "id": product.id,
        "category": product.category,
        "name": product.name,
        "price": product.price,
        "rating": product.rating,
        "attributes": shown,
        "features": list(product.features),
        "description": product.description,
        "reasons": points,
        "reason": reason_sentence(points),
        "image": product.image,
    }


# ---------------------------------------------------------------- całość


def _rank(products: list[Product], category: CategoryDef, budget: Any, attributes: dict) -> list[Product]:
    return sorted(products, key=lambda p: (-score(p, category, budget, attributes), p.price, p.id))


def recommend(requirements: Any, catalog: Catalog | None = None, k: int = TOP_K) -> Recommendation:
    catalog = catalog or load_catalog()
    category_id, budget, attributes = read_requirements(requirements)
    if not category_id:
        raise ValueError("Wymagania nie zawierają kategorii.")
    category = catalog.category(category_id)
    pool = catalog.products_in(category_id)

    found = [p for p in pool if matches(p, category, budget, attributes)]
    if found:
        top = _rank(found, category, budget, attributes)[:k]
        return Recommendation(products=[public_product(p, category, budget, attributes) for p in top])

    result = Recommendation()
    over_budget = sorted((p for p in pool if matches(p, category, budget, attributes, ignore_budget=True)),
                         key=lambda p: (p.price, p.id))
    if over_budget and _is_set(budget):
        nearest = over_budget[0]
        result.nearest = public_product(nearest, category, None, attributes)
        result.suggested_budget = nearest.price
        result.blocking = [BUDGET]
        return result

    # Bez względu na budżet nic nie pasuje: sprawdzamy, który parametr wyklucza wszystkie produkty.
    for name in category.attributes:
        if not _is_set(attributes.get(name)) or not category.attributes[name].required:
            continue
        relaxed = {**attributes, name: ANY}
        if any(matches(p, category, budget, relaxed) for p in pool):
            result.blocking.append(name)
    return result


def describe_for_llm(result: Recommendation) -> list[dict]:
    """Minimalne dane produktów dla modelu językowego: tylko to, co wolno mu powiedzieć."""
    return [{"name": p["name"], "price": p["price"], "attributes": p["attributes"],
             "reasons": p["reasons"], "description": p["description"]} for p in result.products]
