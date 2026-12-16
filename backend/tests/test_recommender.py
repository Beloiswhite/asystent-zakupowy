import pytest

from app.catalog import ANY, load_catalog
from app.recommender import public_product, recommend, screen_label

CONTRACT_FIELDS = {"id", "category", "name", "price", "rating", "attributes", "features", "reason", "image"}


def req(category, budget=None, **attributes):
    return {"category": category, "budget_max": budget, "attributes": attributes}


def names(result):
    return [p["name"] for p in result.products]


def test_headphones_like_in_variant_1():
    result = recommend(req("sluchawki", 200, typ="nauszne", lacznosc="bezprzewodowe", kolor="czarny"))
    assert names(result) == ["Nordtone H3", "Nordtone H1", "Echo Arc 200"]  # tak samo jak w symulacji frontendu
    assert all(p["price"] <= 200 for p in result.products)
    assert result.products[0]["reason"].startswith("11 zł poniżej budżetu, ma wybrany kolor (czarny)")


def test_result_has_contract_fields():
    product = recommend(req("laptopy", 4000, przeznaczenie="do nauki")).products[0]
    assert CONTRACT_FIELDS <= set(product)
    assert all(isinstance(v, str) for v in product["attributes"].values())


def test_is_deterministic():
    r = req("buty", 400, przeznaczenie="do biegania", rozmiar=42)
    assert names(recommend(r)) == names(recommend(r)) == names(recommend(dict(r)))


def test_size_must_be_in_product_range():
    result = recommend(req("buty", 1000, przeznaczenie="na siłownię", rozmiar=47))
    assert names(result) and all(n in {"Siła Max", "Siła Lift"} for n in names(result))
    for p in result.products:
        lo, hi = map(int, p["attributes"]["rozmiar"].split("–"))
        assert lo <= 47 <= hi


def test_any_value_is_not_a_filter():
    with_any = recommend(req("sluchawki", 120, typ=ANY, lacznosc=ANY))
    assert names(with_any) and all(p["price"] <= 120 for p in with_any.products)


def test_color_preference_raises_rank_without_filtering():
    result = recommend(req("sluchawki", 400, typ="douszne", lacznosc="bezprzewodowe", kolor="niebieski"))
    assert result.products[0]["name"] == "Echo Buds Sport"
    assert any(p["attributes"]["kolor"] != "niebieski" for p in result.products)
    assert "a nie niebieski" in result.products[1]["reason"]


def test_noise_cancelling_preference():
    result = recommend(req("sluchawki", 300, typ="nauszne", lacznosc="bezprzewodowe", redukcja_szumow="tak"))
    assert result.products[0]["name"] == "Pulse Go ANC"


def test_laptop_ram_minimum_and_screen_preferences():
    result = recommend(req("laptopy", 7000, przeznaczenie="do gier", ram=32))
    assert result.products[0]["attributes"]["ram"] == "32 GB RAM"
    small = recommend(req("laptopy", 6000, przeznaczenie="do gier", ekran=14))
    assert small.products[0]["name"] == "Kruk G14"


def test_budget_is_used_well():
    """W ramach budżetu wygrywa lepszy (droższy) sprzęt o podobnej ocenie."""
    result = recommend(req("laptopy", 2600, przeznaczenie="do nauki"))
    assert result.products[0]["price"] >= 2299


def test_no_results_suggests_cheapest_option_and_budget():
    result = recommend(req("sluchawki", 20, typ="douszne", lacznosc="przewodowe"))
    assert not result.found
    assert result.nearest["name"] == "Brzmik In 5"
    assert result.suggested_budget == 49
    assert result.blocking == ["budget_max"]


def test_impossible_attributes_report_blocking_parameter():
    result = recommend(req("buty", 1000, przeznaczenie="na siłownię", rozmiar=48))
    assert not result.found and result.nearest is None
    assert result.blocking == ["rozmiar"]


def test_no_budget_means_no_limit():
    result = recommend(req("laptopy", None, przeznaczenie="do gier"))
    assert result.products[0]["name"] == "Kruk G16 Pro"
    assert "poniżej budżetu" not in result.products[0]["reason"]


def test_accepts_pydantic_like_objects():
    class Req:
        category = "sluchawki"
        budget_max = 100
        attributes = {"typ": "douszne", "lacznosc": "bezprzewodowe"}
    assert names(recommend(Req())) == ["Echo Buds Lite"]


def test_errors_for_missing_or_unknown_category():
    with pytest.raises(ValueError):
        recommend({"budget_max": 100})
    with pytest.raises(KeyError):
        recommend(req("lodowki", 100))


def test_display_values():
    assert screen_label(15.6) == "15,6 cala" and screen_label(14) == "14 cali"
    catalog = load_catalog()
    product = public_product(catalog.get("s4"), catalog.category("sluchawki"))
    assert product["attributes"]["redukcja_szumow"] == "z redukcją szumów"
