# Instalacja i uruchomienie (Windows)

Instrukcja od czystego komputera z Windows 10 lub 11. Polecenia wpisuje się w PowerShell. Części oznaczone „backend” działają po zakończeniu zadań osoby A (L6-A1, L6-A2, L7-A1, L8-A1, L9-A1); do tego czasu interfejs działa w trybie demonstracyjnym.

## 1. Programy

| Program | Po co | Instalacja |
|---|---|---|
| Git | pobranie repozytorium | `winget install Git.Git` |
| Python 3.11 lub nowszy | backend i testy | `winget install Python.Python.3.12` (zaznacz „Add to PATH”) |
| Ollama | lokalny model językowy i wektory | `winget install Ollama.Ollama` |
| Chrome lub Edge | interfejs, mikrofon | zwykle już jest |

Po instalacji otwórz nowe okno PowerShell, żeby polecenia `git`, `python` i `ollama` były widoczne.

## 2. Repozytorium

```powershell
cd E:\DEV
git clone https://github.com/Beloiswhite/asystent-zakupowy.git
cd asystent-zakupowy
```

## 3. Sam interfejs (tryb demonstracyjny, bez backendu)

```powershell
cd frontend
python -m http.server 8080
```

Otwórz `http://localhost:8080`. Dodaj `?debug=1` do adresu, żeby zobaczyć panel testowy (symulacja błędów, pobieranie nagrań, czasy etapów). Nagrywanie głosu wymaga zgody przeglądarki na mikrofon; w trybie demonstracyjnym rozpoznany tekst to kolejne zdania przykładowej rozmowy.

## 4. Środowisko Pythona

```powershell
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Jeśli PowerShell blokuje aktywację środowiska, wykonaj raz `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.

Testy modułów osoby B (bez modeli i bez internetu):

```powershell
python -m pytest
```

## 5. Modele (backend)

```powershell
ollama pull qwen2.5:7b      # model językowy, ok. 4,7 GB; słabszy komputer: llama3.2:3b
ollama pull bge-m3          # model wektorowy do bazy wiedzy, ok. 1,2 GB
python scripts/download_voices.py   # głosy Piper (L7-A1)
python scripts/build_index.py       # indeks bazy wiedzy (L9-A1)
```

Model faster-whisper pobiera się automatycznie przy pierwszym rozpoznaniu mowy (model `small`, ok. 0,5 GB). Wymagania sprzętowe: 16 GB RAM dla `qwen2.5:7b`, 8 GB dla `llama3.2:3b`; karta graficzna nie jest wymagana, ale przyspiesza odpowiedzi.

## 6. Uruchomienie całości (backend)

```powershell
cd backend
.venv\Scripts\Activate.ps1
uvicorn app.main:app --reload
```

Otwórz `http://localhost:8000/?mode=api`. Albo ustaw na stałe `modes` w `frontend/js/config.js` na `'api'`. Każdy moduł można przełączyć osobno, np. `?stt=api` (tylko rozpoznawanie mowy przez backend).

## 7. Testy interfejsu (E2E)

```powershell
pip install -r ..\tests\e2e\requirements.txt
python -m playwright install chromium
cd ..
python -m pytest tests/e2e
```

Z działającym backendem (dodatkowe testy oznaczone `backend`):

```powershell
$env:E2E_BASE_URL = "http://localhost:8000"
python -m pytest tests/e2e
```

## Najczęstsze problemy

| Objaw | Przyczyna i rozwiązanie |
|---|---|
| Przycisk mikrofonu nie pojawia się | Strona otwarta jako plik z dysku albo przeglądarka bez MediaRecorder. Otwórz przez `http://localhost`. |
| „Brak zgody na mikrofon” | Kliknij ikonę kłódki przy adresie i zezwól na mikrofon. |
| „Brak połączenia z serwerem” | Backend nie działa albo strona jest w trybie `api` bez backendu. Uruchom `uvicorn` albo usuń `?mode=api`. |
| „Asystent jest chwilowo niedostępny” | Ollama nie działa lub model nie jest pobrany. Sprawdź `ollama list`. |
| Odpowiedzi nie są czytane | Przeglądarka blokuje dźwięk bez kliknięcia: naciśnij raz „Odsłuchaj”. |
