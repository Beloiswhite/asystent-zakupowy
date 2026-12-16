# Plan realizacji: laboratoria 5–10

Zespół: **Osoba A – Bimek2137** (backend i modele: serwer, STT, TTS, LLM, RAG) i **Osoba B – Beloiswhite** (interfejs i dane: frontend, przetwarzanie audio i tekstu, katalog, rekomender, baza wiedzy). Każde laboratorium dzielimy tak, żeby obie osoby pracowały równolegle, a moduły jednej osoby miały jasne wejście i wyjście dla drugiej. Laboratorium 5 zrealizowała osoba B, dlatego w laboratorium 6 osoba A dodatkowo przygotowuje szkielet backendu.

Terminy zakładają jedno laboratorium na tydzień i przerwę świąteczną 23.12–3.01 jako bufor. Każde laboratorium to kamień milowy (milestone) na GitHubie, a każde zadanie to osobne issue z identyfikatorem z tego planu.

## Harmonogram

| Lab | Temat | Termin | Osoba A (Bimek2137) | Osoba B (Beloiswhite) | Wspólnie |
|---|---|---|---|---|---|
| [5](#laboratorium-5-interfejs-graficzny) | Interfejs graficzny | 16.12.2026 (śr) | – | [L5-B1](#l5-b1-interfejs-graficzny-z-symulacją-backendu) | – |
| [6](#laboratorium-6-rozpoznawanie-mowy-stt) | Rozpoznawanie mowy (STT) | 22.12.2026 (wt) | [L6-A1](#l6-a1-szkielet-backendu-fastapi), [L6-A2](#l6-a2-model-stt-faster-whisper-i-endpoint-apistt) | [L6-B1](#l6-b1-nagrywanie-mowy-w-interfejsie), [L6-B2](#l6-b2-przetwarzanie-plików-audio-w-pythonie) | [L6-AB1](#l6-ab1-testy-rozpoznawania-mowy-i-wybór-modelu) |
| [7](#laboratorium-7-synteza-mowy-tts) | Synteza mowy (TTS) | 10.01.2027 (nd) | [L7-A1](#l7-a1-model-tts-piper-i-endpoint-apitts) | [L7-B1](#l7-b1-normalizacja-tekstu-przed-syntezą), [L7-B2](#l7-b2-odtwarzanie-odpowiedzi-w-interfejsie) | – |
| [8](#laboratorium-8-lokalny-model-językowy-llm) | Lokalny model językowy (LLM) | 17.01.2027 (nd) | [L8-A1](#l8-a1-klient-ollama-parametry-i-instrukcje-systemowe), [L8-A2](#l8-a2-menedżer-dialogu-i-endpointy-czatu), [L8-A3](#l8-a3-testy-jakości-odpowiedzi-i-analiza-ograniczeń-modelu) | [L8-B1](#l8-b1-katalog-produktów-i-opis-kategorii), [L8-B2](#l8-b2-rekomender-produktów), [L8-B3](#l8-b3-integracja-interfejsu-z-modelem-i-zestaw-testowy) | – |
| [9](#laboratorium-9-baza-wiedzy-i-rag) | Baza wiedzy i RAG | 24.01.2027 (nd) | [L9-A1](#l9-a1-indeks-i-wyszukiwanie-fragmentów), [L9-A2](#l9-a2-integracja-rag-z-modelem-językowym) | [L9-B1](#l9-b1-dokumenty-bazy-wiedzy), [L9-B2](#l9-b2-odczyt-i-podział-dokumentów), [L9-B3](#l9-b3-źródła-odpowiedzi-w-interfejsie) | [L9-AB1](#l9-ab1-testy-skuteczności-rag) |
| [10](#laboratorium-10-integracja-modułów) | Integracja modułów | 31.01.2027 (nd) | [L10-A1](#l10-a1-testy-integracyjne-backendu), [L10-A2](#l10-a2-stabilność-pomiary-i-uruchamianie) | [L10-B1](#l10-b1-testy-funkcjonalne-interfejsu), [L10-B2](#l10-b2-schematy-i-dokumentacja-końcowa) | [L10-AB1](#l10-ab1-poprawki-integracyjne-raport-i-prezentacja) |

Zależności między laboratoriami: STT i TTS (lab 6–7) działają z czatem w symulacji, bo interfejs ma osobny tryb dla każdego modułu. Prawdziwy czat (lab 8) korzysta z katalogu i rekomendera, a RAG (lab 9) rozszerza menedżer dialogu. Lab 10 sprawdza całość.

## Laboratorium 5: interfejs graficzny

**Termin: 16.12.2026 (śr).** Zrealizowane: interfejs webowy z symulacją backendu, opis w `docs/interfejs.md`.

Kolejność: zadanie zamknięte.

| Wymaganie z zajęć | Zadania |
|---|---|
| 1–7. Struktura, komponenty, komunikacja, interakcje, stany, spójność, przygotowanie do integracji | [L5-B1](#l5-b1-interfejs-graficzny-z-symulacją-backendu) |

### L5-B1: Interfejs graficzny z symulacją backendu

**Osoba B (Beloiswhite)** (zrealizowane)

- Układ: nagłówek ze stanem, rozmowa, paragon „Twoje wymagania”; zasady Gestalt opisane w `docs/interfejs.md`.
- Komponenty: przyciski, pole wiadomości, podpowiedzi, karty produktów z ilustracjami, komunikaty, okno potwierdzenia.
- Warstwa `api.js` z jednym interfejsem dla backendu i symulacji (`mock-api.js`), stany aplikacji, tryb ciemny, widok mobilny.

Gotowe, gdy: interfejs działa po otwarciu `frontend/index.html` i przechodzi cztery warianty schematu.

## Laboratorium 6: rozpoznawanie mowy (STT)

**Termin: 22.12.2026 (wt).** Nagranie z przeglądarki trafia do backendu, jest przetwarzane w Pythonie i zamieniane na tekst przez model faster-whisper.

Kolejność: na początku tygodnia L6-A1 (szkielet backendu) i L6-B2 (moduł audio), bo L6-A2 korzysta z obu. L6-B1 można robić od razu na symulacji.

| Wymaganie z zajęć | Zadania |
|---|---|
| 1. Nagrywanie i odczytywanie sygnału dźwiękowego | [L6-B1](#l6-b1-nagrywanie-mowy-w-interfejsie), [L6-B2](#l6-b2-przetwarzanie-plików-audio-w-pythonie) |
| 2. Obsługa plików audio i ich przetwarzanie w Pythonie | [L6-B2](#l6-b2-przetwarzanie-plików-audio-w-pythonie) |
| 3. Integracja modelu STT | [L6-A2](#l6-a2-model-stt-faster-whisper-i-endpoint-apistt) |
| 4. Konfiguracja parametrów modelu | [L6-A2](#l6-a2-model-stt-faster-whisper-i-endpoint-apistt), [L6-AB1](#l6-ab1-testy-rozpoznawania-mowy-i-wybór-modelu) |
| 5. Przetwarzanie wyników i przekazanie tekstu do interfejsu | [L6-A2](#l6-a2-model-stt-faster-whisper-i-endpoint-apistt), [L6-B1](#l6-b1-nagrywanie-mowy-w-interfejsie) |
| 6. Integracja z interfejsem graficznym | [L6-B1](#l6-b1-nagrywanie-mowy-w-interfejsie) |
| 7. Obsługa błędów nagrywania, przetwarzania i rozpoznawania | [L6-A2](#l6-a2-model-stt-faster-whisper-i-endpoint-apistt), [L6-B1](#l6-b1-nagrywanie-mowy-w-interfejsie), [L6-B2](#l6-b2-przetwarzanie-plików-audio-w-pythonie) |

### L6-A1: Szkielet backendu FastAPI

**Osoba A (Bimek2137)**

- `backend/app/main.py` z aplikacją FastAPI i `GET /health` zwracającym stan modułów (STT, TTS, LLM, RAG: `ready` / `loading` / `unavailable`).
- `config.py` (pydantic-settings) czytający `.env`; `.env.example` ze wszystkimi ustawieniami.
- Serwowanie katalogu `frontend/` przez `StaticFiles`, żeby interfejs i API działały pod jednym adresem.
- `schemas.py` według kontraktu z README: `Requirements`, `Product`, `ChatRequest`, `ChatResponse`, `SttResponse`, `TtsRequest`, `TtsResponse`, `ErrorResponse`.
- `requirements.txt`, `.gitignore` (środowisko wirtualne, `__pycache__`, `models/`, `data/recordings/`, `data/tts_cache/`, `data/index.npz`).

Gotowe, gdy: `uvicorn app.main:app` startuje, `/health` zwraca 200, a `http://localhost:8000` pokazuje interfejs.

### L6-A2: Model STT faster-whisper i endpoint /api/stt

**Osoba A (Bimek2137)**

- `stt.py`: model faster-whisper ładowany raz przy starcie, rozpoznawanie w osobnym wątku (`run_in_threadpool`), żeby nie blokować serwera.
- Parametry w `.env`: `STT_MODEL` (base / small / medium, domyślnie small), `STT_LANGUAGE=pl`, `STT_BEAM_SIZE=5`, `STT_VAD_FILTER=true`, `STT_DEVICE=cpu`, `STT_COMPUTE_TYPE=int8`.
- `POST /api/stt` (multipart, pole `audio`) → `{text, language, confidence, duration_s, processing_ms}`; audio przygotowuje `audio.py` z L6-B2.
- Oczyszczenie transkrypcji: zbędne spacje, wielka litera na początku, odrzucenie typowych „halucynacji” Whispera przy ciszy.
- Błędy: 503 `stt_unavailable` (model się nie załadował), 422 `no_speech` (pusta transkrypcja); czas rozpoznawania w logach.

Gotowe, gdy: nagranie „Chcę słuchawki do dwustu złotych” wraca jako poprawny tekst w mniej niż 5 s na CPU (model small).

Zależy od: [L6-A1](#l6-a1-szkielet-backendu-fastapi), [L6-B2](#l6-b2-przetwarzanie-plików-audio-w-pythonie).

### L6-B1: Nagrywanie mowy w interfejsie

**Osoba B (Beloiswhite)** (zrealizowane)

- `js/recorder.js`: nagrywanie przez MediaRecorder (`audio/webm;codecs=opus`) zamiast Web Speech API (usunięcie `voice.js`).
- Przycisk mikrofonu start/stop, wskaźnik poziomu dźwięku (AnalyserNode) i licznik czasu, automatyczne zatrzymanie po 30 s.
- Wysłanie nagrania do `/api/stt`, stan „Rozpoznaję mowę…”, wstawienie tekstu do pola, żeby użytkownik mógł go sprawdzić przed wysłaniem.
- Komunikaty: brak zgody na mikrofon, brak mikrofonu, za krótkie nagranie, `no_speech`, `stt_unavailable`, brak połączenia.
- Osobne tryby w `config.js` dla `chat`, `stt` i `tts` (czat zostaje w symulacji do lab 8); symulacja STT w `mock-api.js`; aktualizacja `docs/interfejs.md`.

Gotowe, gdy: nagranie z przeglądarki trafia do backendu, a rozpoznany tekst pojawia się w polu wiadomości.

Zależy od: [L6-A2](#l6-a2-model-stt-faster-whisper-i-endpoint-apistt).

### L6-B2: Przetwarzanie plików audio w Pythonie

**Osoba B (Beloiswhite)** (zrealizowane)

- `audio.py`: dekodowanie nagrania (webm, ogg, wav, mp3) przez PyAV do tablicy numpy: 16 kHz, mono, float32.
- Walidacja: rozmiar do 5 MB, długość 0,5–30 s, wykrycie ciszy po poziomie RMS.
- Przycięcie ciszy na początku i końcu, normalizacja głośności do −1 dBFS.
- Opcjonalny zapis WAV przez soundfile do `data/recordings/` (`SAVE_RECORDINGS=true`), przydatny do testów L6-AB1.
- Błędy 422: `audio_invalid`, `audio_too_short`, `audio_too_long`, `no_speech`; testy pytest na wygenerowanych sygnałach (sinus, cisza, za długi plik, uszkodzony plik).

Gotowe, gdy: testy przechodzą, a `stt.py` dostaje gotową tablicę numpy zamiast surowego pliku.

Zależy od: [L6-A1](#l6-a1-szkielet-backendu-fastapi).

### L6-AB1: Testy rozpoznawania mowy i wybór modelu

**Wspólnie** (część osoby B zrealizowana: zdania do nagrań i skrypt oceny WER)

- Każda osoba nagrywa 10 zdań z rozmów z asystentem (kategorie, ceny, rozmiary, „nie wiem”), razem 20 plików w `tests/data/stt/` z oczekiwanym tekstem.
- `scripts/eval_stt.py`: WER (pakiet jiwer) i czas rozpoznawania dla modeli base, small i medium.
- Wybór modelu domyślnego; `docs/stt.md`: konfiguracja, wyniki, ograniczenia (liczby, szum, akcent).

Gotowe, gdy: w `docs/stt.md` jest tabela WER i czasów, a model domyślny jest uzasadniony.

Zależy od: [L6-A2](#l6-a2-model-stt-faster-whisper-i-endpoint-apistt), [L6-B2](#l6-b2-przetwarzanie-plików-audio-w-pythonie).

## Laboratorium 7: synteza mowy (TTS)

**Termin: 10.01.2027 (nd).** Odpowiedzi asystenta są normalizowane, zamieniane na mowę przez Piper z polskim głosem, zapisywane i odtwarzane w interfejsie.

Kolejność: najpierw L7-B1 (normalizacja), bo L7-A1 przepuszcza przez nią tekst. Przerwa świąteczna 23.12–3.01 to bufor na zaległości z lab 6.

| Wymaganie z zajęć | Zadania |
|---|---|
| 1. Integracja modelu TTS | [L7-A1](#l7-a1-model-tts-piper-i-endpoint-apitts) |
| 2. Przygotowanie i normalizacja tekstu | [L7-B1](#l7-b1-normalizacja-tekstu-przed-syntezą) |
| 3. Parametry syntezy: głos, szybkość, wysokość | [L7-A1](#l7-a1-model-tts-piper-i-endpoint-apitts), [L7-B2](#l7-b2-odtwarzanie-odpowiedzi-w-interfejsie) |
| 4. Generowanie wypowiedzi na podstawie odpowiedzi asystenta | [L7-A1](#l7-a1-model-tts-piper-i-endpoint-apitts), [L7-B2](#l7-b2-odtwarzanie-odpowiedzi-w-interfejsie) |
| 5. Zapisywanie i odtwarzanie plików audio | [L7-A1](#l7-a1-model-tts-piper-i-endpoint-apitts), [L7-B2](#l7-b2-odtwarzanie-odpowiedzi-w-interfejsie) |
| 6. Integracja z interfejsem graficznym | [L7-B2](#l7-b2-odtwarzanie-odpowiedzi-w-interfejsie) |
| 7. Obsługa błędów generowania, zapisu i odtwarzania | [L7-A1](#l7-a1-model-tts-piper-i-endpoint-apitts), [L7-B2](#l7-b2-odtwarzanie-odpowiedzi-w-interfejsie) |

### L7-A1: Model TTS Piper i endpoint /api/tts

**Osoba A (Bimek2137)**

- `tts.py` z biblioteką `piper-tts`; głosy `pl_PL-gosia-medium` i `pl_PL-darkman-medium` pobierane skryptem `scripts/download_voices.py` do `models/piper/` (poza repozytorium).
- Parametry: głos, szybkość (`length_scale`), zmienność intonacji (`noise_scale`, `noise_w_scale`), głośność. Piper nie zmienia wysokości głosu; opcjonalnie przesunięcie w post-processingu (librosa) i opis tego ograniczenia.
- Tekst przechodzi przez `text_normalize.py` z L7-B1 przed syntezą.
- `POST /api/tts` `{text, voice, speed}` → `{audio_url, duration_s, cached}`; zapis WAV w `data/tts_cache/` pod nazwą z SHA-1 tekstu i parametrów (ponowne użycie), limit 200 plików z usuwaniem najstarszych, `GET /audio/{plik}`.
- Błędy: 503 `tts_unavailable`, 422 `text_empty` i `text_too_long` (ponad 1000 znaków), 404 dla nieistniejącego pliku; `docs/tts.md` z konfiguracją i ograniczeniami.

Gotowe, gdy: typowa odpowiedź asystenta zamienia się w plik WAV w mniej niż 2 s, a ponowne zapytanie zwraca plik z pamięci podręcznej.

Zależy od: [L6-A1](#l6-a1-szkielet-backendu-fastapi), [L7-B1](#l7-b1-normalizacja-tekstu-przed-syntezą).

### L7-B1: Normalizacja tekstu przed syntezą

**Osoba B (Beloiswhite)** (zrealizowane)

- `text_normalize.py`: liczby i ceny słownie (`num2words`, `lang="pl"`) z odmianą „złoty / złote / złotych”.
- Jednostki i rozmiary: GB, Hz, h, mAh, cale, „rozmiar 42”; skróty: np., itp., ok., m.in., tj.
- Usuwanie znaczników markdown, emoji i zbędnych nawiasów; podział długiej odpowiedzi na zdania.
- Odmiana liczebników i rzeczowników w mianowniku, bierniku i dopełniaczu po przyimkach („do dwustu złotych”); testy pytest (co najmniej 20 przypadków), opis w `docs/tts.md`.

Gotowe, gdy: „Nordtone H3 za 189 zł, 16 GB RAM” → „Nordtone H3 za sto osiemdziesiąt dziewięć złotych, szesnaście gigabajtów RAM”.

### L7-B2: Odtwarzanie odpowiedzi w interfejsie

**Osoba B (Beloiswhite)** (zrealizowane)

- Przycisk „Odsłuchaj” przy każdej odpowiedzi asystenta i przełącznik „Czytaj odpowiedzi na głos” (zapamiętany w przeglądarce).
- Panel ustawień głosu: wybór głosu i szybkości, przekazywany do `/api/tts`.
- Stan „Odtwarzam…” z możliwością zatrzymania; odtwarzanie przerywa się po wysłaniu nowej wiadomości i przed nagrywaniem.
- Symulacja TTS w `mock-api.js` (syntezator przeglądarki), żeby działało przed lab 8.
- Błędy: zablokowane automatyczne odtwarzanie (pokazać przycisk), błąd pobrania pliku, `tts_unavailable`; odpowiedź tekstowa zawsze zostaje.

Gotowe, gdy: odpowiedzi są czytane wybranym głosem, a awaria TTS nie przerywa rozmowy.

Zależy od: [L7-A1](#l7-a1-model-tts-piper-i-endpoint-apitts).

## Laboratorium 8: lokalny model językowy (LLM)

**Termin: 17.01.2027 (nd).** Prawdziwy menedżer dialogu z modelem w Ollama zastępuje symulację: wyodrębnia wymagania, dopytuje i opisuje produkty wybrane przez rekomender.

Kolejność: równolegle L8-A1 i L8-B1 (katalog), potem L8-B2 (rekomender) i L8-A2 (dialog, potrzebuje obu). L8-B3 i L8-A3 na koniec tygodnia.

| Wymaganie z zajęć | Zadania |
|---|---|
| 1. Wybór i konfiguracja modelu | [L8-A1](#l8-a1-klient-ollama-parametry-i-instrukcje-systemowe), [L8-A3](#l8-a3-testy-jakości-odpowiedzi-i-analiza-ograniczeń-modelu) |
| 2. Lokalne środowisko Ollama | [L8-A1](#l8-a1-klient-ollama-parametry-i-instrukcje-systemowe) |
| 3. Parametry generowania odpowiedzi | [L8-A1](#l8-a1-klient-ollama-parametry-i-instrukcje-systemowe) |
| 4. Instrukcje systemowe (system prompts) | [L8-A1](#l8-a1-klient-ollama-parametry-i-instrukcje-systemowe) |
| 5. Przesyłanie zapytań i odbieranie odpowiedzi | [L8-A1](#l8-a1-klient-ollama-parametry-i-instrukcje-systemowe), [L8-A2](#l8-a2-menedżer-dialogu-i-endpointy-czatu) |
| 6. Integracja z interfejsem, STT i TTS | [L8-B3](#l8-b3-integracja-interfejsu-z-modelem-i-zestaw-testowy) |
| 7. Testy jakości i spójności, analiza ograniczeń | [L8-A3](#l8-a3-testy-jakości-odpowiedzi-i-analiza-ograniczeń-modelu), [L8-B3](#l8-b3-integracja-interfejsu-z-modelem-i-zestaw-testowy) |
| 8. Obsługa błędów komunikacji i działania modelu | [L8-A1](#l8-a1-klient-ollama-parametry-i-instrukcje-systemowe), [L8-A2](#l8-a2-menedżer-dialogu-i-endpointy-czatu), [L8-B3](#l8-b3-integracja-interfejsu-z-modelem-i-zestaw-testowy) |

### L8-A1: Klient Ollama, parametry i instrukcje systemowe

**Osoba A (Bimek2137)**

- `llm.py` z biblioteką `ollama`: adres i model z `.env`, limit 30 s, do 2 ponowień z opisem błędu w kolejnym zapytaniu.
- Parametry osobno dla wyodrębniania wymagań (`temperature` 0.1, `format` = schemat JSON) i dla odpowiedzi (`temperature` 0.6, `top_p` 0.9, `num_ctx` 4096, `num_predict` 300).
- `prompts.py`: rola asystenta, zakres trzech kategorii, język polski, krótkie zdania nadające się do czytania na głos, zakaz wymyślania produktów, cen i parametrów, sposób dopytywania.
- Wyodrębnianie wymagań przez structured outputs (`format=Requirements.model_json_schema()`) i walidację Pydantic.
- Instrukcja przygotowania środowiska: instalacja Ollama, `ollama pull`, wymagania sprzętowe modeli.

Gotowe, gdy: „Chcę czarne nauszne słuchawki do 200 zł” daje poprawny obiekt `Requirements`, także gdy liczba jest zapisana słownie (jak z STT).

Zależy od: [L6-A1](#l6-a1-szkielet-backendu-fastapi).

### L8-A2: Menedżer dialogu i endpointy czatu

**Osoba A (Bimek2137)**

- `dialog.py`: sesje w pamięci, łączenie wymagań, brakujące parametry według `categories.json`, limit 3 dopytań, „nie wiem” jako parametr dowolny.
- Licznik 3 nieudanych prób, rozpoznanie intencji zakończenia, wygasanie sesji po 30 minutach.
- Opis propozycji przez model wyłącznie na podstawie danych produktów zwróconych przez rekomender.
- `POST /api/chat` (wiadomość albo `selected_product_id`) i `DELETE /api/session/{id}`; błędy 503 `llm_unavailable`, 404 `session_expired`.
- Zachowanie zgodne z symulacją w `frontend/js/mock-api.js`, która służy jako specyfikacja.

Gotowe, gdy: wszystkie cztery warianty schematu działają przez API z prawdziwym modelem.

Zależy od: [L8-A1](#l8-a1-klient-ollama-parametry-i-instrukcje-systemowe), [L8-B1](#l8-b1-katalog-produktów-i-opis-kategorii), [L8-B2](#l8-b2-rekomender-produktów).

### L8-A3: Testy jakości odpowiedzi i analiza ograniczeń modelu

**Osoba A (Bimek2137)**

- `scripts/eval_llm.py`: przejście zestawu z L8-B3 dla dwóch modeli (np. `qwen2.5:7b` i `llama3.2:3b` albo Bielik).
- Miary: trafność wyodrębniania pole po polu, odsetek poprawnego JSON, spójność (ten sam wynik w 3 powtórzeniach), czas odpowiedzi.
- `docs/llm.md`: wybór modelu i parametrów, wyniki, ograniczenia (halucynacje, liczby słownie, wydajność na CPU, długość kontekstu).

Gotowe, gdy: w `docs/llm.md` jest porównanie dwóch modeli i uzasadniony wybór domyślnego.

Zależy od: [L8-A1](#l8-a1-klient-ollama-parametry-i-instrukcje-systemowe), [L8-B3](#l8-b3-integracja-interfejsu-z-modelem-i-zestaw-testowy).

### L8-B1: Katalog produktów i opis kategorii

**Osoba B (Beloiswhite)** (zrealizowane)

- `data/products.json`: 3 kategorie po ok. 20 fikcyjnych produktów (id, nazwa, cena, ocena, parametry, cechy, opis 2–3 zdania przydatny później w RAG).
- `data/categories.json`: parametry wymagane i opcjonalne, dozwolone wartości, polskie nazwy, pytania i podpowiedzi odpowiedzi.
- Walidacja obu plików modelami z `schemas.py` w teście pytest.

Gotowe, gdy: oba pliki przechodzą walidację, a każda kombinacja wymaganych parametrów ma co najmniej jeden produkt.

Zależy od: [L6-A1](#l6-a1-szkielet-backendu-fastapi).

### L8-B2: Rekomender produktów

**Osoba B (Beloiswhite)** (zrealizowane)

- `recommender.py` przeniesiony z logiki `mock-api.js` (`matches`, `score`, najbliższa opcja).
- Filtry twarde: kategoria, budżet, wymagane parametry, rozmiar w zakresie; punktacja preferencji (kolor, ekran, ocena, wykorzystanie budżetu); top 3.
- Brak wyników: najtańszy pasujący produkt i propozycja podniesienia budżetu; uzasadnienie każdej propozycji w punktach.
- Testy pytest dla każdej kategorii i przypadków brzegowych.

Gotowe, gdy: testy przechodzą, a wyniki dla tych samych wymagań są zawsze takie same.

Zależy od: [L8-B1](#l8-b1-katalog-produktów-i-opis-kategorii).

### L8-B3: Integracja interfejsu z modelem i zestaw testowy

**Osoba B (Beloiswhite)** (zrealizowane)

- Przełączenie trybu `chat` na `api`: pełny przepływ głos → STT → czat → TTS w interfejsie, obsługa nowych błędów.
- Zestaw 20 wypowiedzi z oczekiwanymi wymaganiami w `tests/data/llm_cases.json`, w tym zapisy jak z STT (liczby słownie, bez polskich znaków, z błędami).
- Poprawki interfejsu po przejściu na prawdziwe odpowiedzi (długie odpowiedzi, czasy, podpowiedzi z backendu).

Gotowe, gdy: rozmowa głosowa od pytania do wyboru produktu działa w interfejsie na prawdziwym backendzie.

Zależy od: [L8-A2](#l8-a2-menedżer-dialogu-i-endpointy-czatu).

## Laboratorium 9: baza wiedzy i RAG

**Termin: 24.01.2027 (nd).** Poradniki, FAQ sklepu i opisy produktów stają się bazą wiedzy: asystent odpowiada na pytania na ich podstawie i podaje źródła.

Kolejność: najpierw L9-B1 i L9-B2 (dokumenty i fragmenty), równolegle L9-A1 na kilku próbnych plikach. Potem L9-A2, L9-B3 i wspólne testy L9-AB1.

| Wymaganie z zajęć | Zadania |
|---|---|
| 1. Przygotowanie i organizacja dokumentów | [L9-B1](#l9-b1-dokumenty-bazy-wiedzy) |
| 2. Odczyt plików TXT, Markdown i JSON | [L9-B2](#l9-b2-odczyt-i-podział-dokumentów) |
| 3. Podział na fragmenty (chunking) | [L9-B2](#l9-b2-odczyt-i-podział-dokumentów) |
| 4. Wyszukiwanie fragmentów na podstawie zapytań | [L9-A1](#l9-a1-indeks-i-wyszukiwanie-fragmentów) |
| 5. Przygotowanie kontekstu | [L9-A2](#l9-a2-integracja-rag-z-modelem-językowym) |
| 6. Integracja RAG z modelem językowym | [L9-A2](#l9-a2-integracja-rag-z-modelem-językowym) |
| 7. Odpowiedzi uwzględniające bazę wiedzy | [L9-A2](#l9-a2-integracja-rag-z-modelem-językowym), [L9-B3](#l9-b3-źródła-odpowiedzi-w-interfejsie) |
| 8. Testy wyszukiwania i odpowiedzi, brak informacji w bazie | [L9-AB1](#l9-ab1-testy-skuteczności-rag) |

### L9-B1: Dokumenty bazy wiedzy

**Osoba B (Beloiswhite)** (zrealizowane)

- `knowledge/poradniki/`: trzy poradniki Markdown (wybór słuchawek, butów sportowych z tabelą rozmiarów, laptopa do nauki, pracy i gier).
- `knowledge/sklep/`: pliki TXT z zasadami fikcyjnego sklepu (dostawa, zwroty, gwarancja, płatności).
- `knowledge/slownik.md`: pojęcia (ANC, kodeki Bluetooth, amortyzacja, drop, RAM, matryca, odświeżanie); opisy produktów z `products.json` jako trzecie źródło (JSON).
- Łącznie ok. 15–20 dokumentów z jasnymi nagłówkami.

Gotowe, gdy: dokumenty pokrywają pytania z zestawu L9-AB1, a 5 pytań z tego zestawu celowo nie ma odpowiedzi w bazie.

Zależy od: [L8-B1](#l8-b1-katalog-produktów-i-opis-kategorii).

### L9-B2: Odczyt i podział dokumentów

**Osoba B (Beloiswhite)** (zrealizowane)

- `rag/loaders.py`: TXT, Markdown z nagłówkami i JSON z produktami → tekst z metadanymi (źródło, tytuł, sekcja, kategoria).
- `rag/chunking.py`: Markdown dzielony po nagłówkach, dłuższe sekcje po ok. 600 znaków z nakładką 100 na granicy zdań, jeden produkt = jeden fragment.
- Testy pytest dla każdego formatu i dla granic fragmentów.

Gotowe, gdy: cała baza wiedzy zamienia się w listę fragmentów z metadanymi bez utraty tekstu.

Zależy od: [L9-B1](#l9-b1-dokumenty-bazy-wiedzy).

### L9-B3: Źródła odpowiedzi w interfejsie

**Osoba B (Beloiswhite)** (zrealizowane)

- Lista „Na podstawie:” pod odpowiedzią (tytuł dokumentu i sekcja) z pola `sources`.
- Stan „Szukam w bazie wiedzy…” i czytelny komunikat, gdy baza nie zawiera odpowiedzi.
- Podpowiedzi przykładowych pytań o wiedzę („Czym jest ANC?”, „Jak zwrócić produkt?”); aktualizacja `docs/interfejs.md`.

Gotowe, gdy: odpowiedzi z bazy wiedzy pokazują źródła, a brak informacji jest jasno zakomunikowany.

Zależy od: [L9-A2](#l9-a2-integracja-rag-z-modelem-językowym).

### L9-A1: Indeks i wyszukiwanie fragmentów

**Osoba A (Bimek2137)**

- `rag/embeddings.py`: wektory z modelu `bge-m3` w Ollama (obsługuje język polski).
- `rag/index.py`: macierz wektorów numpy z metadanymi w `data/index.npz`, przebudowa po zmianie plików (suma kontrolna); `scripts/build_index.py`.
- `rag/retriever.py`: podobieństwo kosinusowe, top-k = 4, próg podobieństwa, opcjonalny filtr po kategorii.

Gotowe, gdy: pytanie „ile mam dni na zwrot?” zwraca na pierwszym miejscu fragment o zwrotach.

Zależy od: [L9-B2](#l9-b2-odczyt-i-podział-dokumentów).

### L9-A2: Integracja RAG z modelem językowym

**Osoba A (Bimek2137)**

- Intencja „pytanie o wiedzę” w `dialog.py` („czym jest ANC?”, „jak długo trwa dostawa?”) obok wyszukiwania produktów.
- Kontekst z oznaczeniem źródeł; instrukcja: odpowiadaj tylko na podstawie kontekstu, a gdy go brakuje, powiedz, że baza nie zawiera tej informacji.
- Uzasadnienia propozycji wzbogacone opisami produktów z bazy wiedzy.
- Pole `sources` w odpowiedzi `/api/chat`; aktualizacja kontraktu w README i schematu blokowego.

Gotowe, gdy: asystent odpowiada na pytania o sklep i pojęcia ze źródłami, a o rzeczy spoza bazy mówi, że ich nie zna.

Zależy od: [L9-A1](#l9-a1-indeks-i-wyszukiwanie-fragmentów), [L8-A2](#l8-a2-menedżer-dialogu-i-endpointy-czatu).

### L9-AB1: Testy skuteczności RAG

**Wspólnie** (część osoby B zrealizowana: pytania testowe, skrypt oceny i wyniki BM25)

- Zestaw 20 pytań: 15 z odpowiedzią w bazie i oczekiwanym źródłem, 5 bez odpowiedzi (`tests/data/rag_cases.json`).
- `scripts/eval_rag.py`: hit@3 i MRR wyszukiwania, porównanie fragmentów 300 / 600 / 1000 znaków i progu podobieństwa.
- Ocena odpowiedzi: zgodność z kontekstem, poprawna reakcja na 5 pytań bez odpowiedzi; wnioski w `docs/rag.md`.

Gotowe, gdy: w `docs/rag.md` są wyniki, wybrane ustawienia i opis ograniczeń.

Zależy od: [L9-A2](#l9-a2-integracja-rag-z-modelem-językowym), [L9-B2](#l9-b2-odczyt-i-podział-dokumentów).

## Laboratorium 10: integracja modułów

**Termin: 31.01.2027 (nd).** Wszystkie moduły działają jako jeden system, przetestowany na poziomie API i interfejsu, z pomiarem czasów i opisem ograniczeń.

Kolejność: l10-A1 i L10-B1 od początku tygodnia, znalezione błędy trafiają do L10-AB1. L10-B2 i raport na koniec.

| Wymaganie z zajęć | Zadania |
|---|---|
| 1. Integracja interfejsu z STT, TTS, LLM i RAG | [L10-B1](#l10-b1-testy-funkcjonalne-interfejsu), [L10-A2](#l10-a2-stabilność-pomiary-i-uruchamianie) |
| 2. Komunikacja i wymiana danych między komponentami | [L10-A1](#l10-a1-testy-integracyjne-backendu), [L10-A2](#l10-a2-stabilność-pomiary-i-uruchamianie) |
| 3. Pełny przepływ od wypowiedzi do odpowiedzi tekstowej i głosowej | [L10-A1](#l10-a1-testy-integracyjne-backendu), [L10-B1](#l10-b1-testy-funkcjonalne-interfejsu) |
| 4. Weryfikacja współpracy modułów i przekazywanych danych | [L10-A1](#l10-a1-testy-integracyjne-backendu) |
| 5. Testy funkcjonalne komponentów i całego systemu | [L10-A1](#l10-a1-testy-integracyjne-backendu), [L10-B1](#l10-b1-testy-funkcjonalne-interfejsu) |
| 6. Identyfikacja i eliminacja błędów integracji | [L10-AB1](#l10-ab1-poprawki-integracyjne-raport-i-prezentacja) |
| 7. Stabilność, poprawność i parametry użytkowe | [L10-A2](#l10-a2-stabilność-pomiary-i-uruchamianie), [L10-AB1](#l10-ab1-poprawki-integracyjne-raport-i-prezentacja) |

### L10-A1: Testy integracyjne backendu

**Osoba A (Bimek2137)**

- pytest z `TestClient` i atrapami Ollama, STT i TTS (uruchamiane bez modeli) oraz osobny zestaw z prawdziwymi modelami.
- Pełny przepływ: audio → tekst → odpowiedź (dialog, RAG, rekomender) → audio; cztery warianty schematu na poziomie API.
- Awaria każdego modułu z osobna: poprawny kod błędu i brak utraty sesji.

Gotowe, gdy: testy integracyjne przechodzą lokalnie u obu osób.

Zależy od: [L9-A2](#l9-a2-integracja-rag-z-modelem-językowym).

### L10-A2: Stabilność, pomiary i uruchamianie

**Osoba A (Bimek2137)**

- Czasy etapów (STT, RAG, LLM, TTS) w logach i w polu `timings` odpowiedzi; `/health` z gotowością modułów.
- Rozgrzanie modeli przy starcie, limity (rozmiar audio, długość tekstu, liczba sesji), obsługa równoległych zapytań.
- `start.ps1`: sprawdza Ollama i modele, uruchamia serwer; pomiar pamięci i czasów odpowiedzi na komputerach obu osób.

Gotowe, gdy: aplikacja uruchamia się jednym poleceniem, a parametry użytkowe są zmierzone.

Zależy od: [L10-A1](#l10-a1-testy-integracyjne-backendu).

### L10-B1: Testy funkcjonalne interfejsu

**Osoba B (Beloiswhite)** (zrealizowane)

- Playwright: cztery warianty schematu na działającej aplikacji (z prawdziwym backendem i z symulacją).
- Nagrywanie i odtwarzanie z wirtualnym mikrofonem Chromium (`--use-fake-device-for-media-stream` z plikiem WAV).
- Poprawki interfejsu wynikające z testów.

Gotowe, gdy: testy E2E przechodzą dla wszystkich wariantów, także z wejściem głosowym.

Zależy od: [L8-B3](#l8-b3-integracja-interfejsu-z-modelem-i-zestaw-testowy), [L9-B3](#l9-b3-źródła-odpowiedzi-w-interfejsie).

### L10-B2: Schematy i dokumentacja końcowa

**Osoba B (Beloiswhite)** (zrealizowane)

- Aktualizacja schematu ogólnego i wariantów o STT, TTS i RAG (jak w przykładzie z zajęć).
- Instrukcja instalacji i uruchomienia od zera na Windows; scenariusze demonstracyjne dla każdego wariantu.

Gotowe, gdy: nowa osoba uruchamia projekt według README bez dodatkowych pytań.

Zależy od: [L10-A2](#l10-a2-stabilność-pomiary-i-uruchamianie).

### L10-AB1: Poprawki integracyjne, raport i prezentacja

**Wspólnie** (część osoby B zrealizowana: raport z testów osoby B w docs/testy.md)

- Błędy znalezione w testach jako issues z etykietą `bug` i ich poprawki.
- `docs/testy.md`: wyniki testów, czasy, zużycie pamięci, ograniczenia systemu.
- Prezentacja i próba demonstracji.

Gotowe, gdy: brak otwartych błędów krytycznych, raport i prezentacja gotowe.

Zależy od: [L10-A1](#l10-a1-testy-integracyjne-backendu), [L10-B1](#l10-b1-testy-funkcjonalne-interfejsu).

## Zasady pracy

- Jedno zadanie = jedno issue = jedna gałąź `feature/<id>-<krótka-nazwa>`, np. `feature/l6-b2-audio`.
- Zmiany trafiają do `main` przez pull request z opisem `Closes #<numer>`; przegląda go druga osoba.
- Każda osoba commituje i otwiera pull requesty ze swojego konta GitHub, z tym samym adresem e-mail co na koncie.
- Opisy commitów po polsku, w trybie rozkazującym („Dodaj…”, „Popraw…”).
- Duże pliki (modele, nagrania, pamięć podręczna TTS, indeks RAG) nie trafiają do repozytorium; skrypty w `scripts/` pobierają lub odtwarzają je lokalnie.
