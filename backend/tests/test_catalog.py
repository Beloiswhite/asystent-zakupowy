import itertools
import json

import pytest
from pydantic import ValidationError

from app.catalog import ANY, Catalog, CategoryDef, DATA_DIR, load_catalog, missing_requirements


@pytest.fixture(scope="module")
def catalog():
    return load_catalog()


def test_catalog_loads_and_validates(catalog):
    assert set(catalog.categories) == {"sluchawki", "buty", "laptopy"}
    assert len(catalog.products) == 60
    for cid in catalog.categories:
        assert len(catalog.products_in(cid)) == 20


def test_every_required_combination_has_a_product(catalog):
    """Każda kombinacja wymaganych parametrów (enum i każdy rozmiar) ma co najmniej jeden produkt."""
    for cid, cat in catalog.categories.items():
        axes = []
        for name, attr in cat.attributes.items():
            if not attr.required:
                continue
            values = attr.values if attr.type == "enum" else range(36, 48) if attr.type == "size" else []
            axes.append([(name, v) for v in values])
        for combo in itertools.product(*axes):
            def ok(p):
                for name, value in combo:
                    if cat.attributes[name].type == "size":
                        if not p.sizes.contains(value):
                            return False
                    elif p.attributes[name] != value:
                        return False
                return True
            assert any(ok(p) for p in catalog.products_in(cid)), f"{cid}: brak produktu dla {combo}"


def test_products_have_descriptions_for_rag(catalog):
    for p in catalog.products:
        assert len(p.description) >= 60, p.id
        assert p.description.endswith("."), p.id


def test_category_helpers(catalog):
    cat = catalog.category("buty")
    assert cat.required == ["przeznaczenie", "rozmiar", "budget_max"]
    assert cat.question("rozmiar") == "Jaki nosisz rozmiar?"
    assert cat.question("budget_max")
    assert cat.suggestions("przeznaczenie")[0] == "Do biegania"
    with pytest.raises(KeyError):
        catalog.category("lodowki")


def test_attribute_accepts(catalog):
    cat = catalog.category("laptopy")
    assert cat.attributes["przeznaczenie"].accepts("Do nauki")
    assert not cat.attributes["przeznaczenie"].accepts("do spania")
    assert cat.attributes["ram"].accepts(16) and not cat.attributes["ram"].accepts(128)
    assert cat.attributes["ekran"].accepts(ANY)


def test_missing_requirements(catalog):
    assert missing_requirements({"category": None}, catalog) == ["category"]
    assert missing_requirements({"category": "sluchawki", "budget_max": 200, "attributes": {}}, catalog) == ["typ", "lacznosc"]
    full = {"category": "sluchawki", "budget_max": None, "attributes": {"typ": "nauszne", "lacznosc": ANY}}
    assert missing_requirements(full, catalog) == ["budget_max"]
    assert missing_requirements({"category": "laptopy", "budget_max": ANY, "attributes": {"przeznaczenie": "do gier"}}, catalog) == []


def test_missing_requirements_accepts_objects(catalog):
    class Req:
        category = "buty"
        budget_max = 300
        attributes = {"przeznaczenie": "na siłownię"}
    assert missing_requirements(Req(), catalog) == ["rozmiar"]


def _raw():
    cats = json.loads((DATA_DIR / "categories.json").read_text(encoding="utf-8"))["categories"]
    prods = json.loads((DATA_DIR / "products.json").read_text(encoding="utf-8"))["products"]
    return {cid: CategoryDef(id=cid, **body) for cid, body in cats.items()}, prods


@pytest.mark.parametrize("change,message", [
    (lambda p: p[0].update(category="lodowki"), "nieznana kategoria"),
    (lambda p: p[0]["attributes"].update(typ="kostne"), "niedozwolona wartość"),
    (lambda p: p[0]["attributes"].pop("typ"), "brak wymaganego atrybutu"),
    (lambda p: p[20].pop("sizes"), "brak zakresu rozmiarów"),
    (lambda p: p[1].update(id=p[0]["id"]), "powtórzony id"),
    (lambda p: p[0]["attributes"].update(waga=5), "nie istnieje"),
])
def test_broken_catalog_is_rejected(change, message):
    cats, prods = _raw()
    change(prods)
    with pytest.raises(ValidationError, match=message):
        Catalog(categories=cats, products=prods)
