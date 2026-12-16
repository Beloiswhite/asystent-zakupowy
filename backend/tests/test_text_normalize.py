import pytest

from app.text_normalize import cardinal, normalize_for_tts as norm, split_sentences

CASES = [
    # ceny i odmiana „złoty”
    ("Nordtone H3 za 189 zł, 16 GB RAM", "Nordtone H3 za sto osiemdziesiąt dziewięć złotych, szesnaście gigabajtów RAM"),
    ("1 zł", "jeden złoty"),
    ("2 zł", "dwa złote"),
    ("5 zł", "pięć złotych"),
    ("12 zł", "dwanaście złotych"),
    ("21 zł", "dwadzieścia jeden złotych"),
    ("22 zł", "dwadzieścia dwa złote"),
    ("189,99 zł", "sto osiemdziesiąt dziewięć złotych dziewięćdziesiąt dziewięć groszy"),
    ("1000 zł", "tysiąc złotych"),
    ("3 000 zł", "trzy tysiące złotych"),
    # dopełniacz po przyimkach
    ("do 200 zł", "do dwustu złotych"),
    ("ok. 3000 zł", "około trzech tysięcy złotych"),
    ("do 40 h na baterii", "do czterdziestu godzin na baterii"),
    ("od 1 do 3 dni", "od jednego do trzech dni"),
    ("rozmiary 39–46", "rozmiary od trzydziestu dziewięciu do czterdziestu sześciu"),
    ("2–3 h", "od dwóch do trzech godzin"),
    # rodzaj żeński
    ("1 h", "jedna godzina"),
    ("2 h", "dwie godziny"),
    ("do 1 h", "do jednej godziny"),
    # jednostki
    ("ekran 144 Hz", "ekran sto czterdzieści cztery herce"),
    ("15,6 cala", "piętnaście przecinek sześć cala"),
    ('17,3"', "siedemnaście przecinek trzy cala"),
    ("5000 mAh", "pięć tysięcy miliamperogodzin"),
    ("waga 240 g", "waga dwieście czterdzieści gramów"),
    ("16GB", "szesnaście gigabajtów"),
    ("2 GB", "dwa gigabajty"),
    ("50% taniej", "pięćdziesiąt procent taniej"),
    ("30 min", "trzydzieści minut"),
    ("ocena 4,6/5", "ocena cztery przecinek sześć na pięć"),
    ("rozmiar 42", "rozmiar czterdzieści dwa"),
    # skróty i skrótowce
    ("np. ANC", "na przykład a en ce"),
    ("Kolor, rozmiar itp. Coś jeszcze?", "Kolor, rozmiar i tak dalej. Coś jeszcze?"),
    ("min. 8 GB", "minimum osiem gigabajtów"),
    ("port USB-C", "port u es be ce"),
    # markdown, emoji, nawiasy
    ("**Nordtone H3** – *najlepszy*", "Nordtone H3 – najlepszy"),
    ("Zobacz [poradnik](https://sklep.pl/poradnik).", "Zobacz poradnik."),
    ("Więcej na https://sklep.pl", "Więcej na"),
    ("Gotowe 🎧!", "Gotowe!"),
    ("Mam 3 propozycje (do 400 zł).", "Mam trzy propozycje, do czterystu złotych."),
    ("- pierwszy punkt\n- drugi punkt", "pierwszy punkt. drugi punkt."),
    ("## Nagłówek\nTreść", "Nagłówek. Treść."),
    # nazwy modeli z cyframi zostają bez zmian
    ("Kruk G15 i Echo Arc 200", "Kruk G15 i Echo Arc dwieście"),
    ("", ""),
]


@pytest.mark.parametrize("text,expected", CASES)
def test_normalize(text, expected):
    assert norm(text) == expected


def test_cardinal_forms():
    assert cardinal(2, "nom", "f") == "dwie"
    assert cardinal(32, "nom", "f") == "trzydzieści dwie"
    assert cardinal(1, "gen") == "jednego"
    assert cardinal(21, "gen") == "dwudziestu jeden"
    assert cardinal(500, "gen") == "pięciuset"
    assert cardinal(4000, "gen") == "czterech tysięcy"


def test_split_sentences():
    assert split_sentences("Pierwsze zdanie. Drugie! Trzecie?") == ["Pierwsze zdanie.", "Drugie!", "Trzecie?"]


def test_split_long_sentence_at_commas():
    long = ", ".join(["fragment numer jeden dwa trzy"] * 12) + "."
    parts = split_sentences(long, max_chars=80)
    assert all(len(p) <= 80 for p in parts)
    assert " ".join(parts).replace(" ,", ",") == long


def test_normalized_text_has_no_digits_except_model_names():
    text = norm("Mam 3 propozycje do 200 zł: Nordtone H3 za 189 zł, Echo Arc 200 za 159,99 zł (do 32 h).")
    leftover = [w for w in text.replace(",", " ").split() if any(c.isdigit() for c in w)]
    assert leftover == ["H3"]
