# Baza wiedzy i RAG

Asystent odpowiada na pytania o sklep, pojęcia i produkty na podstawie własnych dokumentów. Przepływ: dokumenty (`backend/knowledge/`, `backend/data/products.json`) → odczyt (`app/rag/loaders.py`) → podział na fragmenty (`app/rag/chunking.py`) → wektory i indeks (`app/rag/embeddings.py`, `index.py`) → wyszukiwanie (`retriever.py`) → kontekst dla modelu językowego → odpowiedź ze źródłami.

## Dokumenty (L9-B1)

| Plik | Format | Zawartość |
|---|---|---|
| `knowledge/poradniki/sluchawki.md` | Markdown | douszne i nauszne, przewodowe i bezprzewodowe, ANC, bateria, kodeki, mikrofon, IPX, ceny |
| `knowledge/poradniki/buty-sportowe.md` | Markdown | bieganie (amortyzacja, drop, asfalt i teren), siłownia, na co dzień, tabela rozmiarów, wymiana, pielęgnacja |
| `knowledge/poradniki/laptopy.md` | Markdown | do nauki, pracy i gier, RAM, dysk, ekran, bateria i waga, ceny |
| `knowledge/poradniki/pielegnacja.md` | Markdown | czyszczenie słuchawek, zasada 60/60, bateria laptopa, suszenie butów |
| `knowledge/sklep/dostawa.txt`, `zwroty.txt`, `gwarancja.txt`, `platnosci.txt`, `o-sklepie.txt` | TXT | zasady fikcyjnego sklepu: dostawa, 30 dni na zwrot, gwarancja, płatności i raty, kontakt |
| `knowledge/slownik.md` | Markdown | 20 pojęć: ANC, multipoint, kodek, IPX, drop, membrana, RAM, SSD, Hz, IPS/OLED… |
| `knowledge/faq.json` | JSON | 10 pytań i odpowiedzi |
| `data/products.json` | JSON | opisy, parametry i ceny 60 produktów z katalogu |

Łącznie 80 dokumentów (60 produktów, 10 pytań FAQ i 10 plików tekstowych). Pliki zaczynające się od `_` lub `.` są pomijane, więc szkice można trzymać w tym samym katalogu.

## Odczyt i podział na fragmenty (L9-B2)

- **TXT**: pierwsza krótka linia bez kropki to tytuł, reszta to treść.
- **Markdown**: tytuł z nagłówka `#`; fragmenty powstają osobno dla każdej sekcji i znają ścieżkę nagłówków, np. „Jak wybrać buty sportowe › Jak dobrać rozmiar”. Ścieżka trafia do tekstu dla modelu wektorowego (`Chunk.embedding_text`), dzięki czemu krótki fragment nie traci kontekstu.
- **JSON**: każdy rekord to osobny dokument; produkt dostaje opis, parametry, rozmiary, cechy, cenę i ocenę zapisane zdaniami.
- **Pakowanie**: całe akapity, tabele i listy łączone do `size` znaków (domyślnie 600). Za długi akapit dzielony jest na granicy zdań z nakładką do `overlap` znaków (domyślnie 100), za długa tabela po wierszach z powtórzonym nagłówkiem. Rekord JSON do 2 × `size` zostaje w całości.
- **Identyfikatory** fragmentów (`sklep/zwroty#0`, `produkty/s1#0`) są stałe między uruchomieniami, więc indeks można przebudowywać przyrostowo.

Testy: `backend/tests/test_rag_loaders.py`, `test_rag_chunking.py` (m.in. że podział nie gubi żadnego słowa z żadnego dokumentu).

## Zestaw testowy i punkt odniesienia (część L9-AB1)

`backend/tests/data/rag_cases.json` zawiera 20 pytań: 15 z odpowiedzią w bazie (z plikiem, w którym ona jest) i 5 celowo bez odpowiedzi, np. „Ile waży model Nordtone H3?” (w opisie nie ma wagi). Na te pięć asystent powinien odpowiedzieć, że nie ma tej informacji.

`backend/scripts/eval_rag.py` bez backendu uruchamia prosty wyszukiwacz leksykalny BM25 na fragmentach. To punkt odniesienia dla wyszukiwania wektorowego i sprawdzenie, czy dokumenty pokrywają pytania:

| Rozmiar fragmentu | Fragmenty | Średnio znaków | hit@3 | MRR |
|---|---|---|---|---|
| 300 | 148 | 238 | 100% | 0,88 |
| 600 | 113 | 306 | 87% | 0,83 |
| 1000 | 105 | 329 | 93% | 0,86 |

hit@3 to odsetek pytań, dla których fragment ze źródłem odpowiedzi jest wśród trzech najwyżej ocenionych; MRR uwzględnia też pozycję (1 = zawsze pierwszy). BM25 nie rozumie synonimów („za darmo” a „bezpłatna”), więc wyszukiwanie wektorowe powinno dać co najmniej takie wyniki.

Z działającym backendem ten sam skrypt wysyła pytania do `/api/chat` i sprawdza pole `sources` oraz odpowiedzi na pytania bez informacji w bazie:

```powershell
cd backend
python scripts/eval_rag.py --url http://localhost:8000 --out wyniki-rag.json
```

## Wyszukiwanie wektorowe i integracja z modelem (L9-A1, L9-A2)

Opis modelu wektorowego, indeksu, progu podobieństwa, instrukcji dla modelu językowego i wyników z prawdziwym wyszukiwaniem powstaje w zadaniach L9-A1, L9-A2 i we wspólnej części L9-AB1.
