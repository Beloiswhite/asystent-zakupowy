"""Przygotowanie tekstu odpowiedzi do syntezy mowy (zadanie L7-B1).

Model TTS czyta poprawnie zwykłe słowa, ale gubi się na cenach, jednostkach, skrótach,
znacznikach markdown i emoji. Ten moduł zamienia je na pełne polskie słowa, z odmianą
liczebników i rzeczowników:

    >>> normalize_for_tts("Nordtone H3 za 189 zł, do 40 h na baterii")
    'Nordtone H3 za sto osiemdziesiąt dziewięć złotych, do czterdziestu godzin na baterii'

Odmiana obejmuje mianownik/biernik (np. „dwa złote”, „pięć złotych”, „dwie godziny”) oraz
dopełniacz po przyimkach „do”, „od”, „około”, „ponad” itp. („do dwustu złotych”). Inne przypadki
(np. narzędnik po „z”) zostają w mianowniku: tekst jest wtedy zrozumiały, choć nie w pełni
poprawny gramatycznie. Liczby przyklejone do liter (nazwy modeli, np. „H3”, „G15”) zostają
bez zmian, bo model TTS odczytuje je sam.

Użycie w tts.py (osoba A):

    from app.text_normalize import normalize_for_tts, split_sentences
    for sentence in split_sentences(normalize_for_tts(reply)):
        voice.synthesize(sentence, ...)
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass

from num2words import num2words

# ---------------------------------------------------------------- liczebniki

# Dopełniacz każdego słowa, z którego num2words składa liczebnik główny.
_GENITIVE = {
    "zero": "zera", "jeden": "jednego", "dwa": "dwóch", "trzy": "trzech", "cztery": "czterech",
    "pięć": "pięciu", "sześć": "sześciu", "siedem": "siedmiu", "osiem": "ośmiu", "dziewięć": "dziewięciu",
    "dziesięć": "dziesięciu", "jedenaście": "jedenastu", "dwanaście": "dwunastu", "trzynaście": "trzynastu",
    "czternaście": "czternastu", "piętnaście": "piętnastu", "szesnaście": "szesnastu",
    "siedemnaście": "siedemnastu", "osiemnaście": "osiemnastu", "dziewiętnaście": "dziewiętnastu",
    "dwadzieścia": "dwudziestu", "trzydzieści": "trzydziestu", "czterdzieści": "czterdziestu",
    "pięćdziesiąt": "pięćdziesięciu", "sześćdziesiąt": "sześćdziesięciu", "siedemdziesiąt": "siedemdziesięciu",
    "osiemdziesiąt": "osiemdziesięciu", "dziewięćdziesiąt": "dziewięćdziesięciu",
    "sto": "stu", "dwieście": "dwustu", "trzysta": "trzystu", "czterysta": "czterystu", "pięćset": "pięciuset",
    "sześćset": "sześciuset", "siedemset": "siedmiuset", "osiemset": "ośmiuset", "dziewięćset": "dziewięciuset",
    "tysiąc": "tysiąca", "tysiące": "tysięcy", "tysięcy": "tysięcy",
    "milion": "miliona", "miliony": "milionów", "milionów": "milionów",
}

# Po tych słowach liczba i rzeczownik stoją w dopełniaczu.
GENITIVE_TRIGGERS = {"do", "od", "około", "ok", "ponad", "powyżej", "poniżej", "bez", "według", "wg",
                     "spośród", "dla", "oprócz"}


def cardinal(n: int, case: str = "nom", gender: str = "m") -> str:
    """Liczebnik główny słownie. case: 'nom' (mianownik/biernik) albo 'gen' (dopełniacz)."""
    words = num2words(n, lang="pl").split()
    if case == "gen":
        if n == 1:
            return "jednej" if gender == "f" else "jednego"
        out = [_GENITIVE.get(w, w) for w in words]
        if words[-1] == "jeden":       # „dwudziestu jeden” – w złożeniach „jeden” się nie odmienia
            out[-1] = "jeden"
        return " ".join(out)
    if gender == "f":
        if n == 1:
            return "jedna"
        if words[-1] == "dwa":
            words[-1] = "dwie"
    return " ".join(words)


def decimal_words(value: str) -> str:
    """'15,6' -> 'piętnaście przecinek sześć'. Cyfry po przecinku czytane jako liczba."""
    whole, frac = re.split(r"[.,]", value, maxsplit=1)
    frac_words = " ".join(num2words(int(d), lang="pl") for d in frac) if frac.startswith("0") else num2words(int(frac), lang="pl")
    return f"{num2words(int(whole), lang='pl')} przecinek {frac_words}"


# ---------------------------------------------------------------- jednostki


@dataclass(frozen=True)
class Noun:
    nom_sg: str     # jeden złoty
    nom_pl: str     # dwa złote
    gen_pl: str     # pięć złotych
    gen_sg: str     # do jednego złotego, 2,5 złotego
    gender: str = "m"

    def form(self, n: int, case: str, fraction: bool = False) -> str:
        if fraction:
            return self.gen_sg
        if case == "gen":
            return self.gen_sg if n == 1 else self.gen_pl
        if n == 1:
            return self.nom_sg
        if n % 10 in (2, 3, 4) and n % 100 not in (12, 13, 14):
            return self.nom_pl
        return self.gen_pl


ZLOTY = Noun("złoty", "złote", "złotych", "złotego")
GROSZ = Noun("grosz", "grosze", "groszy", "grosza")

UNITS: dict[str, Noun] = {
    "zł": ZLOTY, "PLN": ZLOTY, "gr": GROSZ,
    "h": Noun("godzina", "godziny", "godzin", "godziny", "f"),
    "godz.": Noun("godzina", "godziny", "godzin", "godziny", "f"),
    "min": Noun("minuta", "minuty", "minut", "minuty", "f"),
    "s": Noun("sekunda", "sekundy", "sekund", "sekundy", "f"),
    "ms": Noun("milisekunda", "milisekundy", "milisekund", "milisekundy", "f"),
    "GB": Noun("gigabajt", "gigabajty", "gigabajtów", "gigabajta"),
    "TB": Noun("terabajt", "terabajty", "terabajtów", "terabajta"),
    "MB": Noun("megabajt", "megabajty", "megabajtów", "megabajta"),
    "Hz": Noun("herc", "herce", "herców", "herca"),
    "kHz": Noun("kiloherc", "kiloherce", "kiloherców", "kiloherca"),
    "mAh": Noun("miliamperogodzina", "miliamperogodziny", "miliamperogodzin", "miliamperogodziny", "f"),
    "W": Noun("wat", "waty", "watów", "wata"),
    "g": Noun("gram", "gramy", "gramów", "grama"),
    "kg": Noun("kilogram", "kilogramy", "kilogramów", "kilograma"),
    "cm": Noun("centymetr", "centymetry", "centymetrów", "centymetra"),
    "mm": Noun("milimetr", "milimetry", "milimetrów", "milimetra"),
    "dB": Noun("decybel", "decybele", "decybeli", "decybela"),
    "szt.": Noun("sztuka", "sztuki", "sztuk", "sztuki", "f"),
    "%": Noun("procent", "procent", "procent", "procent"),
    '"': Noun("cal", "cale", "cali", "cala"),
    "″": Noun("cal", "cale", "cali", "cala"),
}

_LETTER = "A-Za-zĄĆĘŁŃÓŚŹŻąćęłńóśźż"
_UNIT_RE = "|".join(re.escape(u) for u in sorted(UNITS, key=len, reverse=True))
_NUMBER_UNIT = re.compile(
    rf"(?<![{_LETTER}\d,.])(\d+(?:[.,]\d+)?)[  ]?({_UNIT_RE})(?![{_LETTER}\d])"
)
_PRICE_WITH_GROSZE = re.compile(r"(?<![\d,.])(\d+),(\d{2})[  ]?(?:zł|PLN)(?![" + _LETTER + r"])")
_BARE_NUMBER = re.compile(rf"(?<![{_LETTER}\d,.])(\d+(?:,\d+)?)(?![{_LETTER}\d])")

# ---------------------------------------------------------------- skróty i symbole

ABBREVIATIONS = {
    "np.": "na przykład", "itp.": "i tak dalej", "itd.": "i tak dalej", "m.in.": "między innymi",
    "tj.": "to jest", "tzn.": "to znaczy", "ok.": "około", "wg": "według", "nr": "numer",
    "tel.": "telefon", "ew.": "ewentualnie", "dot.": "dotyczy", "max.": "maksymalnie", "min.": "minimum",
}

SENTENCE_FINAL = {"itp.", "itd."}

# Skrótowce, które syntezator przeczytałby jak jedno słowo. Słownik łatwo rozszerzyć.
ACRONYMS = {
    "ANC": "a en ce", "USB-C": "u es be ce", "USB": "u es be", "SSD": "es es de", "IPS": "i pe es",
    "OLED": "o led", "Wi-Fi": "łifi", "WiFi": "łifi", "Bluetooth": "blutut", "FAQ": "ef a ku",
}

_EMOJI = re.compile("[\U0001F000-\U0001FAFF☀-➿⬀-⯿️‍⃣]")


def _strip_markdown(text: str) -> str:
    text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", text)                 # [tekst](adres)
    text = re.sub(r"https?://\S+|www\.\S+", "", text)                    # gołe adresy
    text = re.sub(r"`{1,3}([^`]*)`{1,3}", r"\1", text)                   # kod
    text = re.sub(r"(\*\*|__)(.+?)\1", r"\2", text)                      # pogrubienie
    text = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"\1", text)  # kursywa
    text = re.sub(r"(?m)^\s{0,3}#{1,6}\s*", "", text)                    # nagłówki
    text = re.sub(r"(?m)^\s*(?:[-*•]|\d+[.)])\s+", "", text)             # listy
    text = re.sub(r"(?m)^\s*>\s?", "", text)                             # cytaty
    return text


def _lines_to_sentences(text: str) -> str:
    """Każda linia (np. punkt listy) staje się osobnym zdaniem."""
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    out = []
    for line in lines:
        out.append(line if re.search(r"[.!?…:;,]$", line) else line + ".")
    joined = " ".join(out)
    # jeśli tekst był jedną linią bez kropki na końcu, nie dodajemy jej sztucznie
    return joined[:-1] if len(lines) == 1 and not re.search(r"[.!?…:;,]$", lines[0]) else joined


def _expand_abbreviations(text: str) -> str:
    def repl(match: re.Match) -> str:
        word = match.group(0)
        expansion = ABBREVIATIONS[word.lower()]
        if word[0].isupper():
            expansion = expansion[0].upper() + expansion[1:]
        rest = text[match.end():]
        # tylko „itp.” i „itd.” często kończą zdanie; wtedy kropka skrótu jest też kropką zdania
        ends_sentence = word.lower() in SENTENCE_FINAL and (not rest.strip() or re.match(r"\s+[A-ZĄĆĘŁŃÓŚŹŻ][a-ząćęłńóśźż]", rest))
        return expansion + ("." if ends_sentence else "")

    pattern = r"(?<![" + _LETTER + r"])(?:" + "|".join(re.escape(a) for a in sorted(ABBREVIATIONS, key=len, reverse=True)) + r")(?![" + _LETTER + r"])"
    # „min.” bez liczby to skrót, ale „30 min” to jednostka – jednostki obsługujemy wcześniej
    return re.sub(pattern, repl, text, flags=re.IGNORECASE)


def _case_before(text: str, pos: int) -> str:
    previous = re.findall(rf"[{_LETTER}]+", text[max(0, pos - 30):pos])
    return "gen" if previous and previous[-1].lower() in GENITIVE_TRIGGERS else "nom"


def _number_with_unit(match: re.Match, text: str) -> str:
    value, unit = match.group(1), match.group(2)
    noun = UNITS[unit]
    case = _case_before(text, match.start())
    if re.search(r"[.,]", value):
        return f"{decimal_words(value)} {noun.form(0, case, fraction=True)}"
    n = int(value)
    return f"{cardinal(n, case, noun.gender)} {noun.form(n, case)}"


def _price_with_grosze(match: re.Match, text: str) -> str:
    zl, gr = int(match.group(1)), int(match.group(2))
    case = _case_before(text, match.start())
    words = f"{cardinal(zl, case)} {ZLOTY.form(zl, case)}"
    if gr:
        words += f" {cardinal(gr, case)} {GROSZ.form(gr, case)}"
    return words


def _bare_number(match: re.Match, text: str) -> str:
    value = match.group(1)
    if "," in value:
        return decimal_words(value)
    return cardinal(int(value), _case_before(text, match.start()))


def _apply(pattern: re.Pattern, func, text: str) -> str:
    """Jak re.sub, ale funkcja zamiany dostaje tekst już przetworzony przed dopasowaniem,
    żeby wybrać przypadek na podstawie poprzedzającego słowa (także po wcześniejszych zamianach)."""
    result, last = "", 0
    for match in pattern.finditer(text):
        result += text[last:match.start()]
        result += func(_Shifted(match, len(result)), result)
        last = match.end()
    return result + text[last:]


class _Shifted:
    """Dopasowanie z pozycją przeliczoną na tekst po wcześniejszych zamianach."""

    def __init__(self, match: re.Match, start: int):
        self._match = match
        self._start = start

    def group(self, i=0):
        return self._match.group(i)

    def start(self):
        return self._start


# ---------------------------------------------------------------- całość


def normalize_for_tts(text: str) -> str:
    """Zwraca tekst gotowy do przeczytania przez model TTS."""
    if not text:
        return ""
    text = unicodedata.normalize("NFC", text)
    text = _strip_markdown(text)
    text = _EMOJI.sub("", text)
    text = _lines_to_sentences(text)

    text = re.sub(r"(?<=\d)[  ](?=\d{3}(?!\d))", "", text)            # 3 000 -> 3000
    text = re.sub(r"(?<=\d)\.(?=\d{3}(?!\d))", "", text)                   # 3.000 -> 3000
    # zakres liczb: „39–46” -> „od 39 do 46”
    text = re.sub(r"(?<![\w,.])(?<!od )(\d+)\s?[–—-]\s?(\d+)(?![\w,.])", r"od \1 do \2", text)
    text = re.sub(r"(?<=\d)\s?/\s?(?=\d)", " na ", text)                     # 4,6/5 -> 4,6 na 5

    text = _apply(_PRICE_WITH_GROSZE, _price_with_grosze, text)
    text = _apply(_NUMBER_UNIT, _number_with_unit, text)
    text = _expand_abbreviations(text)
    text = _apply(_BARE_NUMBER, _bare_number, text)

    for acronym, spoken in sorted(ACRONYMS.items(), key=lambda kv: len(kv[0]), reverse=True):
        text = re.sub(rf"(?<![{_LETTER}-]){re.escape(acronym)}(?![{_LETTER}-])", spoken, text)

    text = text.replace("&", " i ").replace("+", " plus ")
    text = re.sub(r"[„”\"«»“]", "", text)
    text = re.sub(r"\s*\(\s*", ", ", text)
    text = re.sub(r"\s*\)\s*", ", ", text)
    text = re.sub(r"\s+([,.!?;:…])", r"\1", text)
    text = re.sub(r",\s*([,.!?;:])", r"\1", text)
    text = re.sub(r"^[,\s]+", "", text)
    text = re.sub(r"\s{2,}", " ", text)
    return text.strip(" ,")


def split_sentences(text: str, max_chars: int = 220) -> list[str]:
    """Dzieli tekst na zdania; zbyt długie zdania dzieli dodatkowo po przecinkach."""
    sentences = [s.strip() for s in re.split(r"(?<=[.!?…])\s+", text or "") if s.strip()]
    out: list[str] = []
    for sentence in sentences:
        while len(sentence) > max_chars:
            cut = sentence.rfind(", ", 0, max_chars)
            if cut <= 0:
                cut = sentence.rfind(" ", 0, max_chars)
            if cut <= 0:
                break
            out.append(sentence[:cut + 1].strip())
            sentence = sentence[cut + 1:].strip()
        if sentence:
            out.append(sentence)
    return out
