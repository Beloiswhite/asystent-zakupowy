# Nagrania testowe rozpoznawania mowy

Zestaw do zadania L6-AB1: 20 zdań z typowych rozmów z asystentem (`zdania.json`). Osoba B nagrywa zdania s01–s10, osoba A s11–s20, każde zdanie w osobnym pliku nazwanym jak jego id (`s01.webm`, `s02.webm`…).

Nagrywanie w interfejsie:

1. Otwórz `http://localhost:8000/?debug=1` (albo `frontend/index.html?debug=1` przez lokalny serwer).
2. Naciśnij mikrofon, przeczytaj zdanie normalnym tempem i naciśnij mikrofon ponownie.
3. W panelu testowym kliknij „Pobierz ostatnie nagranie” i zmień nazwę pliku na id zdania.
4. Pliki skopiuj do tego katalogu.

Ocena (po uruchomieniu backendu z `/api/stt`):

```powershell
cd backend
python scripts/eval_stt.py --url http://localhost:8000 --label small --out wyniki-small.json
```

Skrypt wysyła każde nagranie do `/api/stt`, liczy WER (odsetek błędnych słów) i czas rozpoznania. Żeby porównać modele, uruchom backend kolejno z `STT_MODEL=base`, `small`, `medium` i powtórz polecenie z innym `--label`. Wyniki trafiają do `docs/stt.md`.
