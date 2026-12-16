# Synteza mowy

Odpowiedź asystenta przechodzi drogę: tekst z `/api/chat` → normalizacja (`backend/app/text_normalize.py`) → model Piper (`backend/app/tts.py`) → plik WAV → odtwarzanie w interfejsie.

## Normalizacja tekstu (L7-B1)

Model TTS dobrze czyta zwykłe słowa, ale nie wie, jak przeczytać „189 zł”, „16 GB”, „np.” albo „**pogrubienie**”. Funkcja `normalize_for_tts()` zamienia takie fragmenty na pełne polskie słowa przed syntezą, a `split_sentences()` dzieli długą odpowiedź na zdania, żeby synteza mogła zaczynać się od pierwszego zdania i nie przekraczała limitu długości.

| Wejście | Wynik |
|---|---|
| `Nordtone H3 za 189 zł, 16 GB RAM` | Nordtone H3 za sto osiemdziesiąt dziewięć złotych, szesnaście gigabajtów RAM |
| `189,99 zł` | sto osiemdziesiąt dziewięć złotych dziewięćdziesiąt dziewięć groszy |
| `do 200 zł`, `ok. 3 000 zł` | do dwustu złotych, około trzech tysięcy złotych |
| `do 40 h na baterii`, `2 h` | do czterdziestu godzin na baterii, dwie godziny |
| `rozmiary 39–46` | rozmiary od trzydziestu dziewięciu do czterdziestu sześciu |
| `15,6 cala`, `144 Hz`, `5000 mAh` | piętnaście przecinek sześć cala, sto czterdzieści cztery herce, pięć tysięcy miliamperogodzin |
| `np. ANC, m.in. kolor itp.` | na przykład a en ce, między innymi kolor i tak dalej |
| `**Nordtone H3** – *najlepszy* 🎧` | Nordtone H3 – najlepszy |

Zasady:

- **Liczebniki** powstają z biblioteki `num2words` (`lang="pl"`), a rzeczownik po liczbie przyjmuje formę zgodną z liczbą: 1 → „złoty”, 2–4 (poza 12–14) → „złote”, pozostałe → „złotych”. Rodzaj żeński zmienia liczebnik: „jedna godzina”, „dwie godziny”.
- **Dopełniacz** po przyimkach „do”, „od”, „około”, „ponad”, „powyżej”, „poniżej”, „bez”, „według”, „dla”, „oprócz”: „do dwustu złotych”, „od jednego do trzech dni”. W złożeniach „jeden” się nie odmienia („dwudziestu jeden”).
- **Ułamki** dziesiętne są czytane z „przecinek”, a rzeczownik stoi w dopełniaczu liczby pojedynczej: „piętnaście przecinek sześć cala”.
- **Jednostki**: zł, PLN, gr, h, godz., min, s, ms, GB, TB, MB, Hz, kHz, mAh, W, g, kg, cm, mm, dB, szt., %, cale (`"`). Dodanie nowej to jeden wpis w słowniku `UNITS`.
- **Skróty** (np., itp., itd., m.in., tj., tzn., ok., wg, nr, min., max.) i **skrótowce** (ANC, USB-C, SSD, IPS, OLED, Wi-Fi, Bluetooth) mają słowniki `ABBREVIATIONS` i `ACRONYMS`.
- **Usuwane**: znaczniki markdown (pogrubienie, kursywa, nagłówki, listy, kod), linki (zostaje ich tekst), adresy URL, emoji, cudzysłowy. Nawiasy zamieniają się na przecinki, a punkty listy na osobne zdania.
- **Bez zmian** zostają liczby sklejone z literami, czyli nazwy modeli („H3”, „G15”): Piper odczytuje je sam.

Ograniczenia: odmiana obejmuje mianownik, biernik i dopełniacz po wymienionych przyimkach. Po innych przyimkach (np. „z 16 GB” w znaczeniu narzędnika) liczba zostaje w mianowniku, co brzmi zrozumiale, ale nie w pełni poprawnie. Daty, godziny zegarowe i liczebniki porządkowe nie są obsługiwane, bo nie występują w odpowiedziach asystenta.

Testy: `backend/tests/test_text_normalize.py` (ponad 40 przypadków).

## Model i parametry (L7-A1)

Opis modelu Piper, głosów, parametrów syntezy, pamięci podręcznej plików i ograniczeń powstaje w zadaniu L7-A1.
