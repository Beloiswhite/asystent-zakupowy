# Przekazanie dla osoby A

Moduły osoby B (lab 6–10) są gotowe i przetestowane. Ten dokument zbiera wszystko, czego potrzeba do zadań osoby A: jak wywołać moduły B, czego oczekuje interfejs i jak sprawdzić swoją część gotowymi testami. Szczegóły zadań: [`docs/plan.md`](plan.md).

## Od czego zacząć (L6-A1)

- `backend/requirements.txt` zawiera już zależności modułów B. Dopisz swoje w sekcji „Moduły osoby A”: `fastapi`, `uvicorn[standard]`, `pydantic-settings`, `python-multipart` (formularz z nagraniem), `faster-whisper`, `piper-tts`, `ollama`.
- `backend/app/__init__.py`, `backend/pytest.ini` i `.gitignore` (z katalogami `models/`, `data/recordings/`, `data/tts_cache/`, `data/index.npz`) już istnieją.
- `schemas.py` jest Twój. Modele katalogu (`Product`, `CategoryDef`) są w `app/catalog.py` i można je zaimportować zamiast definiować drugi raz.
- Interfejs korzysta z kontraktu API z README. `frontend/js/mock-api.js` zwraca odpowiedzi dokładnie w tym formacie i odtwarza logikę rozmowy z czterech wariantów, więc najprościej porównywać z nim odpowiedzi backendu.

Serwowanie interfejsu z FastAPI (po zarejestrowaniu endpointów API):

```python
from pathlib import Path
from fastapi.staticfiles import StaticFiles

FRONTEND_DIR = Path(__file__).resolve().parents[2] / "frontend"
app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")
```

## Rozpoznawanie mowy (L6-A2): `app/audio.py`

```python
from app.audio import AudioError, prepare_audio

try:
    prepared = prepare_audio(await audio.read(), save_dir=settings.recordings_dir if settings.save_recordings else None)
except AudioError as err:
    return JSONResponse(status_code=422, content={"error": err.code, "detail": err.detail})

segments, info = model.transcribe(prepared.samples, language="pl", beam_size=5, vad_filter=True)
```

- `prepared.samples` to numpy float32, 16 kHz, mono; faster-whisper przyjmuje to bezpośrednio, bez pliku tymczasowego.
- Kody `err.code`: `audio_invalid`, `audio_too_short`, `audio_too_long`, `no_speech` (te same co w kontrakcie, interfejs ma do nich komunikaty).
- Pusta transkrypcja też powinna dać 422 `no_speech`; model niezaładowany: 503 `stt_unavailable`.
- Ocena modeli: nagrania s11–s20 według `backend/tests/data/stt/README.md`, potem `python scripts/eval_stt.py --url http://localhost:8000 --label small`.

## Synteza mowy (L7-A1): `app/text_normalize.py`

```python
from app.text_normalize import normalize_for_tts, split_sentences

for sentence in split_sentences(normalize_for_tts(request.text)):
    voice.synthesize_wav(sentence, wav_file, syn_config=...)
```

- Interfejs wysyła `{text, voice, speed}`; `voice` to `pl_PL-gosia-medium` albo `pl_PL-darkman-medium`, `speed` to 0.85, 1.0 albo 1.15 (lista w `frontend/js/config.js`, `ttsVoices` i `ttsSpeeds`). W Piper `length_scale = 1 / speed`.
- Odpowiedź: `{audio_url: "/audio/<plik>.wav", duration_s, cached}`. Interfejs odtwarza plik przez `<audio>`, więc `GET /audio/{plik}` musi zwracać `audio/wav`.
- Błędy: 503 `tts_unavailable`, 422 `text_empty` / `text_too_long` (limit 1000 znaków jak `maxTtsChars`).
- Normalizacja jest opisana w `docs/tts.md`; sekcję o modelu dopisz pod nią.

## Model językowy i dialog (L8-A1, L8-A2): `app/catalog.py`, `app/recommender.py`

```python
from app.catalog import ANY, load_catalog, missing_requirements
from app.recommender import describe_for_llm, public_product, recommend

catalog = load_catalog()
missing = missing_requirements(requirements, catalog)          # np. ['typ', 'lacznosc'] albo ['budget_max']
cat = catalog.category(requirements["category"])
question = cat.question(missing[0]); chips = cat.suggestions(missing[0])

result = recommend(requirements, catalog)                      # deterministyczny top 3
result.products            # gotowe pole products dla /api/chat (z reason, reasons, description)
describe_for_llm(result)   # minimalne dane dla promptu: model opisuje tylko to
result.nearest, result.suggested_budget, result.blocking       # gdy brak wyników
public_product(catalog.get(product_id), cat, budget, attributes)  # selected_product
```

- Wymagania mają kształt z kontraktu: `{"category", "budget_max", "attributes"}`. Wartość `ANY` (`"dowolny"`) oznacza „nie wiem”; w odpowiedzi API dla budżetu „bez limitu” wysyłaj `budget_max: null`, a `budget_max` nie umieszczaj w `missing`.
- Dozwolone wartości atrybutów (do schematu JSON dla structured outputs): `categories.json`, pole `values` (enum) albo `min`/`max` (rozmiar, ekran, RAM).
- `result.blocking == ["budget_max"]` oznacza, że wystarczy podnieść budżet do `suggested_budget`; inna nazwa oznacza parametr, który wyklucza wszystkie produkty (np. rozmiar 48).
- Interfejs korzysta też z pól `missing`, `asking_about`, `suggestions`, `end_reason` i `timings` (czasy etapów w ms, pokazywane w panelu `?debug=1`).
- Ocena modelu (L8-A3): zestaw `backend/tests/data/llm_cases.json` (20 wypowiedzi, intencje `search`, `cheaper`, `question`, `end`, `out_of_scope`, pole `kontekst` ze stanem rozmowy).

## Baza wiedzy (L9-A1, L9-A2): `app/rag/loaders.py`, `app/rag/chunking.py`

```python
from app.rag.loaders import load_knowledge
from app.rag.chunking import chunk_documents

chunks = chunk_documents(load_knowledge(), size=600, overlap=100)
texts = [c.embedding_text for c in chunks]     # nagłówek + treść: to wysyłaj do bge-m3
# c.id (stały, np. "sklep/zwroty#0"), c.source, c.title, c.section, c.metadata["kind"]
```

- `load_knowledge()` czyta `backend/knowledge/` i opisy produktów z `backend/data/products.json` (80 dokumentów, 113 fragmentów przy 600 znakach).
- Pole `sources` w `/api/chat` dla stanu `answering`: lista `{title, section, path}`, gdzie `path` = `chunk.source`, a `section` = `chunk.section`. Interfejs pokazuje „Na podstawie: tytuł › sekcja”.
- Gdy baza nie zawiera odpowiedzi: `state: "answering"`, `sources: []` i odpowiedź w stylu „Nie mam tej informacji w bazie wiedzy” (skrypt oceny szuka fraz „nie mam”, „nie zawiera”, „brak informacji”).
- Punkt odniesienia: BM25 ma hit@3 87–100% (`docs/rag.md`). Ocena przez API: `python scripts/eval_rag.py --url http://localhost:8000`.

## Testy z prawdziwym backendem (L10-A1)

- `tests/e2e/test_integracja_api.py` pokazuje, jakich odpowiedzi oczekuje interfejs (backend zastępczy w `tests/e2e/fake_backend.py`).
- `E2E_BASE_URL=http://localhost:8000 python -m pytest tests/e2e` uruchamia dodatkowo 3 testy na prawdziwym backendzie (pełny przepływ, pytanie o wiedzę, głos i synteza).
- Wyniki i pomiary dopisz w `docs/testy.md` (sekcja „Parametry użytkowe”).
