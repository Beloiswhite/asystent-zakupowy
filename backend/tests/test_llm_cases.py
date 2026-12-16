"""Sprawdza, że zestaw testowy dla modelu językowego jest spójny z katalogiem."""
import json
from pathlib import Path

from app.catalog import ANY, load_catalog

CASES = json.loads((Path(__file__).parent / "data" / "llm_cases.json").read_text(encoding="utf-8"))


def test_twenty_unique_cases_with_stt_variants():
    ids = [c["id"] for c in CASES["przypadki"]]
    assert len(ids) == 20 == len(set(ids))
    assert sum(c["stt"] for c in CASES["przypadki"]) >= 5


def test_every_intent_is_covered():
    intents = {c["oczekiwane"]["intent"] for c in CASES["przypadki"]}
    assert intents == set(CASES["intencje"])


def test_expected_requirements_use_catalog_vocabulary():
    catalog = load_catalog()
    for case in CASES["przypadki"]:
        expected = case["oczekiwane"]
        for source in filter(None, [expected, (case["kontekst"] or {}).get("requirements")]):
            category = source.get("category")
            if not category:
                continue
            cat = catalog.category(category)
            for name, value in source.get("attributes", {}).items():
                assert name in cat.attributes, (case["id"], name)
                assert value == ANY or cat.attributes[name].accepts(value), (case["id"], name, value)
        for name in (case["kontekst"] or {}).get("asking_about", []):
            assert name == "budget_max" or name in catalog.category(case["kontekst"]["requirements"]["category"]).attributes
