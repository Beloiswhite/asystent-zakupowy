# Testy i parametry systemu

Raport z laboratorium 10. Część osoby B jest uzupełniona; wyniki testów integracyjnych backendu, czasy odpowiedzi modeli i zużycie pamięci dopisuje osoba A (L10-A1, L10-A2), a wspólne wnioski powstają w L10-AB1.

## Testy modułów (pytest, `backend/tests`)

Uruchomienie: `cd backend; python -m pytest`. Nie wymagają modeli ani internetu.

| Plik | Testy | Co sprawdza |
|---|---|---|
| `test_audio.py` | 20 | dekodowanie webm/opus, wav; 16 kHz mono; przycinanie ciszy; normalizacja; kody błędów `audio_invalid`, `audio_too_short`, `audio_too_long`, `no_speech` |
| `test_text_normalize.py` | 47 | ceny i odmiana „złoty”, dopełniacz po przyimkach, rodzaj żeński, jednostki, skróty, markdown, emoji, podział na zdania |
| `test_catalog.py` | 13 | walidacja katalogu i kategorii, pokrycie każdej kombinacji wymaganych parametrów, brakujące wymagania, odrzucanie błędnych danych |
| `test_recommender.py` | 15 | filtry twarde, rozmiar w zakresie, preferencje, ranking, determinizm, brak wyników z propozycją budżetu, format kontraktu API |
| `test_rag_loaders.py` | 11 | odczyt TXT, Markdown, JSON (produkty, FAQ, dowolne rekordy), BOM, pomijanie szkiców, błędny JSON |
| `test_rag_chunking.py` | 12 | ścieżki nagłówków, pakowanie akapitów, nakładka, dzielenie tabel, brak utraty tekstu dla całej bazy przy 300/600/1000 znaków |
| `test_eval_stt.py` | 6 | WER i skrypt oceny rozpoznawania mowy (z serwerem zastępczym) |
| `test_eval_rag.py` | 6 | zestaw pytań, BM25, miary hit@3 i MRR, tryb API (z serwerem zastępczym) |
| `test_llm_cases.py` | 3 | zgodność zestawu 20 wypowiedzi z katalogiem |
| **Razem** | **133** | wszystkie przechodzą |

## Testy interfejsu (Playwright, `tests/e2e`)

Uruchomienie: `python -m pytest tests/e2e` (instrukcja w `docs/uruchomienie.md`). Chromium dostaje wirtualny mikrofon, więc nagrywanie jest testowane bez prawdziwego mikrofonu.

| Plik | Testy | Co sprawdza |
|---|---|---|
| `test_warianty.py` | 16 + 3 | cztery warianty schematu na symulacji: tekst i głos, czytanie na głos, zakończenie przyciskiem, słowami i przez wygaśnięcie sesji, puste i za długie wiadomości, trzy nieudane próby, brak wyników, „nie wiem”, nagranie za krótkie, bez mowy i anulowane, pytanie spoza bazy wiedzy, brak połączenia, awaria modelu, awaria STT i TTS, widok na telefonie; 3 testy z prawdziwym backendem (`E2E_BASE_URL`) |
| `test_integracja_api.py` | 8 | tryb API z backendem zastępczym zgodnym z kontraktem i prawdziwym rekomenderem: głos → `/api/stt` → `/api/chat` → `/api/tts`, błędy 503, 404 i 422 |
| **Razem** | **24 + 3** | 24 przechodzą; 3 czekają na backend |

## Jakość danych i wyszukiwania

- Zestaw 20 wypowiedzi do oceny modelu językowego: `backend/tests/data/llm_cases.json` (wyniki w `docs/llm.md`, L8-A3).
- Zestaw 20 nagrań do oceny rozpoznawania mowy: `backend/tests/data/stt/` (wyniki w `docs/stt.md`, L6-AB1).
- Baza wiedzy: wyszukiwacz leksykalny BM25 znajduje źródło odpowiedzi w top 3 dla 87–100% pytań zależnie od rozmiaru fragmentu (`docs/rag.md`).

## Parametry użytkowe (L10-A2)

Czasy etapów (STT, RAG, LLM, TTS), czas całej odpowiedzi i zużycie pamięci zmierzone na komputerach obu osób. Interfejs pokazuje ostatnie czasy w panelu testowym (`?debug=1`) na podstawie pól `timings` i `processing_ms`.
