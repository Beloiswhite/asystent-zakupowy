# Interfejs graficzny asystenta

Interfejs to aplikacja webowa w katalogu [`frontend/`](../frontend/), napisana w HTML, CSS i JavaScripcie bez frameworka. Działa samodzielnie w trybie demonstracyjnym, w którym backend jest symulowany w przeglądarce, a po zmianie jednego ustawienia łączy się z backendem FastAPI zgodnie z kontraktem API z [README](../README.md#kontrakt-api-wspólny-dla-obu-osób).

![Rekomendacje produktów](interfejs/03-propozycje.png)

## Uruchomienie

| Cel | Jak |
|---|---|
| Demonstracja bez backendu | Otwórz `frontend/index.html` w przeglądarce. |
| Demonstracja z panelem testowym | Otwórz `frontend/index.html?debug=1`. Panel w prawym dolnym rogu pokazuje tryb każdego modułu, symuluje błędy (brak połączenia, awaria modelu językowego, rozpoznawania lub syntezy mowy, brak mowy w nagraniu, wolna odpowiedź, wygaśnięcie sesji) i pozwala pobrać ostatnie nagranie. |
| Nagrywanie głosu | Uruchom serwer w katalogu `frontend/` (`python -m http.server 8080`) i otwórz `http://localhost:8080`. Mikrofon działa tylko na stronie z `localhost` albo `https`, a nie zawsze na pliku otwartym z dysku. |
| Praca z backendem | Każdy moduł ma osobny tryb w `js/config.js` (`modes.chat`, `modes.stt`, `modes.tts`). W adresie: `?mode=api` dla wszystkich albo np. `?stt=api` tylko dla rozpoznawania mowy. Frontend powinien być serwowany przez FastAPI z tego samego adresu co API (patrz [Integracja](#7-integracja-z-pozostałymi-modułami)). |

## 1. Struktura i hierarchia wizualna

Ekran dzieli się na trzy strefy o różnej roli:

```
┌──────────────────────────────────────────────────────────────────────────┐
│ [logo] Asystent Zakupowy                     ( ● stan )  [Nowa rozmowa]  │  nagłówek
├───────────────────────────────────────────────────┬──────────────────────┤
│                                                   │ ┌──────────────────┐ │
│  (ikona) ┌ odpowiedź asystenta ┐                  │ │ Twoje wymagania  │ │
│          └─────────────────────┘                  │ │ Kategoria ...... │ │
│                       ┌ wiadomość użytkownika ┐   │ │ Typ ............ │ │
│                       └───────────────────────┘   │ │ Łączność ....... │ │
│  (ikona) ┌ karta 1 ┐ ┌ karta 2 ┐ ┌ karta 3 ┐      │ │ Budżet ... 200 zł│ │
│          └─────────┘ └─────────┘ └─────────┘      │ └/\/\/\/\/\/\/\/\/┘ │
│                                                   │                      │
│  (podpowiedź) (podpowiedź) (podpowiedź)           │   Zakończ rozmowę    │
│ ┌───────────────────────────────────────────────┐ │                      │
│ │ pole wiadomości                  (mic) [Wyślij] │ │                      │
│ └───────────────────────────────────────────────┘ │                      │
└───────────────────────────────────────────────────┴──────────────────────┘
          rozmowa (maks. 760 px szerokości)             paragon (340 px)
```

1. **Nagłówek** mówi, gdzie użytkownik jest i w jakim stanie jest system: nazwa, zakres asystenta („Słuchawki, buty sportowe i laptopy”), wskaźnik stanu i przycisk nowej rozmowy.
2. **Rozmowa** jest główną strefą pracy. Najnowsza odpowiedź i karty produktów są najważniejsze na ekranie, a pole wiadomości z przyciskiem „Wyślij” zamyka kolumnę na dole, tam gdzie użytkownik kontynuuje rozmowę.
3. **Paragon „Twoje wymagania”** pokazuje, co asystent już zrozumiał i o co jeszcze zapyta. Jest drugorzędny, więc stoi z boku na ciemniejszym tle.

Hierarchię budują rozmiar, kontrast i kolor: zielony kolor marki oznacza wyłącznie działania i wiadomości użytkownika, żółta metka oznacza wyłącznie cenę, a pierwsza karta ma etykietę „Najlepsze dopasowanie”, obramowanie i pełny przycisk, podczas gdy pozostałe mają przycisk obrysowany. Treść czatu ma szerokość maks. 760 px, żeby wiersze nie były zbyt długie do czytania.

## 2. Zasady percepcji wizualnej Gestalt

| Zasada | Gdzie | Jak działa |
|---|---|---|
| Bliskość | wiadomości | Kolejne wiadomości jednego nadawcy dzieli 6 px, a zmianę nadawcy 22 px, więc wiadomości układają się w tury rozmowy. Godzina pojawia się raz pod grupą, a ikona asystenta tylko przy pierwszej wiadomości grupy. |
| Bliskość | podpowiedzi | Przyciski z gotowymi odpowiedziami leżą tuż nad polem wiadomości, bo są inną formą wpisania odpowiedzi. |
| Bliskość | karta produktu | Nazwa, ocena i cena tworzą jedną grupę, parametry drugą, uzasadnienie trzecią, a przycisk wyboru zamyka kartę. |
| Podobieństwo | wiadomości | Wszystkie wiadomości użytkownika są zielone i po prawej, wszystkie odpowiedzi asystenta białe i po lewej z ikoną. |
| Podobieństwo | kolory | Jeden kolor ma jedno znaczenie: zielony to działanie, żółta metka to cena, czerwony to błąd, bursztynowy to ostrzeżenie (np. brak wyników). |
| Podobieństwo | karty | Karty produktów mają identyczny układ, więc łatwo porównać te same informacje w różnych produktach. |
| Ciągłość | rozmowa | Rozmowa biegnie jedną kolumną z góry na dół, a wiadomości są wyrównane do dwóch stałych krawędzi. |
| Ciągłość | paragon | Kropki prowadzą wzrok od nazwy parametru do jego wartości. |
| Ciągłość | karty | Karty stoją w kolejności rankingu od lewej. Na telefonie widać fragment następnej karty, co sygnalizuje, że pasek można przewinąć. |
| Domknięcie | logo | Obrys torby ma przerwy, które oko samo uzupełnia do pełnego kształtu. |
| Domknięcie | paragon | Zygzakowata dolna krawędź sugeruje wydruk oderwany od dłuższej rolki. |
| Domknięcie | wskaźnik pisania | Trzy kropki są odbierane jako jeden znak „asystent pisze…”. |
| Figura i tło | cały ekran | Białe dymki, karty i pole wiadomości są figurą na chłodnym, szarym tle. Paragon jest jasną kartką z cieniem na ciemniejszym tle panelu. |
| Figura i tło | stany | Okno potwierdzenia leży na przyciemnionym tle. Po wyborze produktu wybrana karta zostaje wyróżniona, a pozostałe są przygaszone. |

## 3. Komponenty interfejsu

| Komponent | Klasa CSS | Opis |
|---|---|---|
| Przyciski | `.btn--primary`, `.btn--outline`, `.btn--ghost`, `.btn--quiet-danger`, `.btn--danger` | Główne działanie, działanie drugorzędne w tej samej roli, działanie neutralne, wyjście z rozmowy, potwierdzenie zakończenia. Wysokość 44 px (wygodny cel dotyku). |
| Pole wiadomości | `.composer` | Rośnie wraz z tekstem do 160 px. Enter wysyła, Shift+Enter dodaje nowy wiersz. Od 400 znaków pokazuje licznik, powyżej 500 blokuje wysłanie i wyjaśnia dlaczego. |
| Mikrofon i pasek nagrywania | `.icon-btn`, `.recbar` | Nagrywanie przez MediaRecorder (`js/recorder.js`). W trakcie nagrania pole tekstowe zastępuje pasek z czasem („0:07 / 0:30”), wskaźnikiem poziomu dźwięku i przyciskiem „Anuluj”; mikrofon zmienia się w przycisk „stop”. Nagranie trafia do `/api/stt`, a rozpoznany tekst do pola, żeby użytkownik mógł go sprawdzić przed wysłaniem. Limit 30 s, minimum 0,5 s, Esc anuluje. |
| Przycisk „Odsłuchaj” | `.speak` | W wierszu z godziną każdej odpowiedzi asystenta. Pobiera nagranie z `/api/tts` (w symulacji używa syntezatora przeglądarki) i je odtwarza; w trakcie zmienia się w „Zatrzymaj”. Naraz gra tylko jedna odpowiedź. |
| Panel „Głos asystenta” | `.voice-panel` | Pod paragonem: przełącznik „Czytaj odpowiedzi na głos”, wybór głosu i tempa (wolniej, normalnie, szybciej). Ustawienia są zapamiętywane w przeglądarce. |
| Podpowiedzi | `.chip` | Gotowe odpowiedzi z pola `suggestions` odpowiedzi backendu (na starcie: przykładowe zapytania). |
| Dymki wiadomości | `.msg`, `.msg--hint`, `.msg--warn`, `.msg--error` | Zwykła odpowiedź, podpowiedź przy niezrozumiałej wiadomości, ostrzeżenie (brak wyników, przerwanie wyszukiwania), błąd techniczny z przyciskami „Spróbuj ponownie” i „Zakończ rozmowę”. |
| Wskaźnik pisania | `.typing` | Trzy kropki i nazwa bieżącego etapu: „Analizuję wiadomość…”, „Szukam w katalogu…”, „Szukam w bazie wiedzy…”, „Przygotowuję propozycje…”. |
| Karta produktu | `.product` | Obraz z pola `image` albo ilustracja SVG w kolorze produktu, nazwa, ocena, metka z ceną, parametry, uzasadnienie, rozwijany „Opis produktu” (pole `description`) i przycisk „Wybieram”. |
| Źródła odpowiedzi | `.sources` | Pod odpowiedzią na pytanie o wiedzę: „Na podstawie:” i lista dokumentów z bazy wiedzy (tytuł i sekcja, ścieżka pliku w podpowiedzi po najechaniu). Gdy baza nie zawiera odpowiedzi, wiadomość ma postać podpowiedzi (ikona „i”) bez źródeł. |
| Karta wyboru | `.selection` | Podsumowanie wybranego produktu, a pod nią pytanie o nowe wyszukiwanie. |
| Paragon wymagań | `.receipt` | Parametry jako wiersze z wartością, „?” (brakuje), wyróżnieniem (asystent właśnie o to pyta) lub „dowolny”. Budżet jest „sumą” na dole. Zmieniona wartość jest na chwilę podświetlana. Po wyborze pojawia się pieczątka „Wybrano”. |
| Wskaźnik stanu | `.status` | Kropka i tekst w nagłówku (szczegóły w punkcie 5). |
| Okno potwierdzenia | `dialog.dialog` | Potwierdzenie przed usunięciem rozmowy („Zakończ rozmowę”, „Nowa rozmowa” w trakcie wyszukiwania). |
| Panel testowy | `.debug` | Tylko z `?debug=1`: tryby modułów, symulacja błędów, pobranie ostatniego nagrania i czasy etapów z pola `timings` oraz `processing_ms` rozpoznawania mowy. |

## 4. Mechanizm komunikacji z asystentem

```
app.js  ──►  api.js  ──►  backend FastAPI  (modes.<moduł> = 'api')
 (sterowanie)  │
               └────►  mock-api.js         (modes.<moduł> = 'mock')
recorder.js ──► app.js  (nagranie z mikrofonu jako Blob)
ui.js  ◄── app.js     (widok: tylko rysuje to, co dostanie)
```

Oba klienty mają ten sam interfejs: `health()`, `sendMessage()`, `selectProduct()`, `endSession()`, `transcribe()` i `synthesize()`. `create()` w `api.js` składa jednego klienta z części backendowych i symulowanych zgodnie z trybem każdego modułu, więc np. rozpoznawanie mowy może już działać przez backend, a czat jeszcze w symulacji. Funkcje `normalizeResponse()` i `normalizeTranscript()` uzupełniają brakujące pola odpowiedzi, a każdy błąd jest zamieniany na `ApiError` z kodem z kontraktu API (`no_speech`, `stt_unavailable`…) albo ogólnym (`network`, `timeout`, `server`).

Przebieg nagrania głosowego:

1. Kliknięcie mikrofonu: przeglądarka pyta o zgodę, potem zaczyna się nagrywanie (webm/opus), a stan w nagłówku zmienia się na „Nagrywam… mów teraz”.
2. Ponowne kliknięcie (albo upływ 30 s) kończy nagranie; Esc lub „Anuluj” je odrzuca.
3. Nagranie trafia do `/api/stt`, a pasek pokazuje „Rozpoznaję mowę…”.
4. Rozpoznany tekst pojawia się w polu z podpowiedzią „Sprawdź rozpoznany tekst i naciśnij „Wyślij””. Przy niskiej pewności rozpoznania podpowiedź ostrzega, że tekst może być niedokładny.

Odtwarzanie odpowiedzi (`js/player.js`):

1. Po kliknięciu „Odsłuchaj” albo, przy włączonym czytaniu na głos, po każdej nowej odpowiedzi tekst trafia do `/api/tts` razem z wybranym głosem i tempem. Backend normalizuje go (liczby, jednostki, skróty) i zwraca adres pliku WAV.
2. Ten sam tekst z tymi samymi ustawieniami nie jest syntezowany drugi raz: interfejs pamięta adres pliku.
3. Odtwarzanie zatrzymuje się po wysłaniu nowej wiadomości, rozpoczęciu nagrywania, nowej rozmowie albo po naciśnięciu Esc.

Przebieg wysłania wiadomości:

1. Sprawdzenie treści (niepusta, maks. 500 znaków). Pusta wiadomość nie zostaje wysłana, a pod polem pojawia się podpowiedź.
2. Dymek użytkownika trafia do rozmowy, pole się czyści, a przyciski na czas przetwarzania są blokowane.
3. Pojawia się wskaźnik pisania, a wskaźnik stanu w nagłówku pokazuje bieżący etap.
4. Odpowiedź jest rysowana według pola `state`, a paragon jest odświeżany.

| `state` w odpowiedzi | Reakcja interfejsu |
|---|---|
| `asking` | Pytanie asystenta i podpowiedzi odpowiedzi; na paragonie wyróżnione parametry z `asking_about`. |
| `recommending` | Odpowiedź i karty produktów; starsze propozycje zostają zablokowane. |
| `no_results` | Ostrzeżenie (bursztynowe) z propozycją zmiany kryteriów. |
| `out_of_scope` | Podpowiedź (ikona „i”) z przykładowymi zapytaniami. |
| `answering` | Odpowiedź na pytanie o wiedzę ze źródłami z pola `sources`; paragon wymagań się nie zmienia, więc po pytaniu można wrócić do wyszukiwania. |
| `selected` | Karta wyboru, pieczątka na paragonie, pytanie o nowe wyszukiwanie. |
| `ended` | Pożegnanie, zablokowane pole wiadomości, przycisk „Nowa rozmowa”. |

| Błąd | Reakcja interfejsu |
|---|---|
| `network`, `timeout` | Stan „Brak połączenia z serwerem”, wiadomość oznaczona „Nie wysłano”, przyciski „Spróbuj ponownie” i „Zakończ rozmowę”. |
| `llm_unavailable` | Stan „Asystent niedostępny”, komunikat, że historia i wymagania zostały zachowane, te same przyciski. |
| `session_expired` | Komunikat o wygaśnięciu sesji po 30 minutach i przycisk „Nowa rozmowa”. |
| `server` | Ogólny komunikat i możliwość ponowienia. |

| Błąd nagrania lub rozpoznawania | Reakcja interfejsu (pod polem wiadomości) |
|---|---|
| brak zgody na mikrofon, brak mikrofonu, mikrofon zajęty | Wyjaśnienie, co zrobić, i propozycja wpisania wiadomości. |
| nagranie krótsze niż 0,5 s, `audio_too_short` | „Nagranie było za krótkie…” |
| `audio_too_long`, nagranie ponad 5 MB | Prośba o krótszą wiadomość (do 30 s). |
| `no_speech` | „Nie usłyszałem mowy. Mów bliżej mikrofonu…” |
| `audio_invalid` | Prośba o ponowne nagranie. |
| `stt_unavailable`, `network`, `timeout` | Informacja, że rozpoznawanie jest niedostępne, i propozycja wpisania wiadomości; rozmowa trwa dalej. |

| Błąd syntezy lub odtwarzania | Reakcja interfejsu |
|---|---|
| `tts_unavailable`, `network`, `timeout`, `server` | Przycisk „Odsłuchaj” na czerwono, podpowiedź, że odpowiedź jest dostępna jako tekst; rozmowa trwa dalej. |
| `text_too_long` | Informacja, że odpowiedź jest za długa do przeczytania. |
| zablokowane automatyczne odtwarzanie | Prośba o naciśnięcie „Odsłuchaj” (przeglądarki wymagają kliknięcia przed pierwszym dźwiękiem). |
| błąd pobrania lub odtworzenia pliku | Prośba o ponowienie. |

„Spróbuj ponownie” wysyła tę samą wiadomość jeszcze raz, więc użytkownik nie musi jej przepisywać.

## 5. Stany aplikacji

| Stan | Wskaźnik w nagłówku | Co dzieje się w rozmowie |
|---|---|---|
| Gotowy | zielona kropka, „Gotowy” (z backendem) lub pusta kropka, „Tryb demonstracyjny” | Pole wiadomości aktywne. |
| Przetwarzanie | pulsująca kropka i nazwa etapu | Wskaźnik pisania z tym samym etapem, zablokowane przyciski. |
| Nagrywanie | czerwona pulsująca kropka, „Nagrywam… mów teraz” | Pasek nagrywania z czasem i poziomem dźwięku, mikrofon jako przycisk „stop”. |
| Rozpoznawanie mowy | pulsująca kropka, „Rozpoznaję mowę…” | Pasek z tym samym komunikatem, mikrofon i „Wyślij” nieaktywne. |
| Odtwarzanie | zielona pulsująca kropka, „Odtwarzam odpowiedź…” | Przycisk przy odpowiedzi zmienia się w „Zatrzymaj”. |
| Brak połączenia / asystent niedostępny | czerwone tło | Dymek błędu z możliwością ponowienia. |
| Zakończona | szara kropka, „Rozmowa zakończona” lub „Wyszukiwanie przerwane” | Pole wiadomości zastąpione paskiem z przyciskiem „Nowa rozmowa”, paragon przygaszony. |

| | |
|---|---|
| ![Start](interfejs/01-start.png) Start: powitanie, przykładowe zapytania, pusty paragon | ![Dopytywanie](interfejs/02-dopytywanie.png) Dopytywanie: na paragonie wyróżnione brakujące parametry |
| ![Wybór](interfejs/04-wybor.png) Wybór produktu: karta wyboru i pieczątka na paragonie | ![Błąd modelu](interfejs/05-blad-modelu.png) Błąd modelu: wiadomość „Nie wysłano” i ponowienie |
| ![Błędne dane](interfejs/06-bledne-dane.png) Prośba spoza zakresu i brak wyników | ![Zakończenie](interfejs/07-zakonczenie.png) Zakończenie przez użytkownika |
| ![Potwierdzenie](interfejs/08-potwierdzenie.png) Okno potwierdzenia | ![Tryb ciemny](interfejs/10-tryb-ciemny.png) Tryb ciemny |

![Widok na telefonie](interfejs/09-telefon.png)

Na telefonie paragon zwija się do paska z podsumowaniem („Buty sportowe, do 400 zł”), a karty produktów tworzą przewijany poziomo pasek.

## 6. Spójność, czytelność i intuicyjność

- **Jedno źródło stylu.** Kolory, kroje pisma, cienie i odstępy są zdefiniowane raz jako zmienne CSS w `:root`, a tryb ciemny tylko podmienia ich wartości.
- **Kroje pisma.** Bricolage Grotesque dla nazwy, nazw produktów i cen; Atkinson Hyperlegible dla treści, bo został zaprojektowany z myślą o czytelności i wyraźnie odróżnia podobne znaki (stąd przekreślone zero); IBM Plex Mono wyłącznie na paragonie, jak na wydruku z kasy.
- **Spójne nazwy działań.** Przycisk „Zakończ rozmowę” otwiera okno „Zakończyć rozmowę?” z przyciskiem „Zakończ rozmowę”, po czym stan zmienia się na „Rozmowa zakończona”.
- **Komunikaty, które prowadzą dalej.** Każdy komunikat o problemie mówi, co się stało i co zrobić: ponowić, zmienić kryteria albo zacząć od nowa.
- **Zapobieganie błędom.** Pusta lub za długa wiadomość nie zostanie wysłana, przycisk „Wyślij” jest wtedy nieaktywny, działania usuwające dane wymagają potwierdzenia, a dyktowany tekst nie jest wysyłany bez sprawdzenia.
- **Dostępność.** Rozmowa ma `role="log"`, a wskaźnik stanu `role="status"`, więc czytniki ekranu ogłaszają nowe wiadomości i zmiany stanu. Wszystkie elementy działają z klawiatury i mają widoczny fokus, jest link „Przejdź do pola wiadomości”, animacje wyłączają się przy ustawieniu „ogranicz ruch”, a tekst ma wystarczający kontrast w obu motywach.
- **Responsywność.** Powyżej 900 px dwie kolumny, poniżej zwijany paragon, poniżej 600 px karty w poziomym pasku i uproszczony nagłówek.
- **Bezpieczeństwo.** Tekst od użytkownika i z backendu jest wstawiany jako `textContent`, więc nie może wstrzyknąć kodu HTML.

## 7. Integracja z pozostałymi modułami

**Backend (osoba A).** Interfejs korzysta z kontraktu z README. Poza polami podstawowymi rozumie pola opcjonalne, które warto zwracać, bo zasilają paragon i podpowiedzi:

| Pole | Typ | Zastosowanie |
|---|---|---|
| `missing` | lista nazw parametrów, np. `["typ", "budget_max"]` | Wiersze „?” na paragonie. |
| `asking_about` | lista nazw parametrów | Wyróżnione wiersze, o które asystent właśnie pyta. |
| `suggestions` | lista tekstów | Przyciski z gotowymi odpowiedziami. |
| `selected_product` | produkt | Karta wyboru po `state: "selected"`. |
| `end_reason` | `"user"` lub `"failed_attempts"` | Odmiana komunikatu przy `state: "ended"`. |
| `products[].image` | adres obrazu | Zdjęcie zamiast ilustracji. |
| `products[].rating`, `products[].features`, `products[].category` | liczba, lista, tekst | Ocena na karcie, cechy, dobór ilustracji. |

Wartość `"dowolny"` w `requirements.attributes` oznacza, że użytkownik odpowiedział „nie wiem” lub „obojętnie”. Kody błędów: HTTP 503 → model niedostępny, HTTP 404 lub 410 albo `{"error": "session_expired"}` → sesja wygasła. Frontend czeka na odpowiedź do 100 s (`requestTimeoutMs`), bo backend może trzy razy czekać po 30 s na Ollama.

Serwowanie frontendu przez FastAPI (w `backend/app/main.py`, po zarejestrowaniu endpointów API):

```python
from pathlib import Path
from fastapi.staticfiles import StaticFiles

FRONTEND_DIR = Path(__file__).resolve().parents[2] / "frontend"
app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")
```

**Testy integracji.** `tests/e2e/test_integracja_api.py` uruchamia interfejs w trybie `?mode=api` z backendem zastępczym (`tests/e2e/fake_backend.py`), który odpowiada dokładnie według kontraktu, a produkty bierze z prawdziwego katalogu i rekomendera. Testy sprawdzają przepływ głos → `/api/stt` → `/api/chat` → `/api/tts` oraz reakcje na błędy 503, 404 i 422. Gdy backend osoby A będzie gotowy, te same scenariusze można uruchomić na nim (`E2E_BASE_URL`, patrz `tests/e2e/conftest.py`).

**Symulacja jako specyfikacja.** `js/mock-api.js` zwraca odpowiedzi dokładnie w formacie kontraktu i odtwarza zachowanie z czterech wariantów schematu (limit 3 dopytań, licznik 3 nieudanych prób, „nie wiem” jako parametr dowolny, propozycja podniesienia budżetu, wygasanie sesji). Można jej używać jako wzorca przy pisaniu menedżera dialogu i porównywać odpowiedzi backendu z odpowiedziami symulacji.

**Dane (osoba B).** Nazwy kategorii i parametrów wyświetlane na paragonie są w `js/ui.js` (`CATEGORY_LABELS`, `ATTR_LABELS`). Po dodaniu kategorii lub parametru do `categories.json` wystarczy dopisać tam polską nazwę. Parametr bez polskiej nazwy i tak się wyświetli, pod nazwą techniczną zaczynającą się wielką literą.

## Struktura plików

```
frontend/
├── index.html          struktura strony
├── assets/favicon.svg
├── css/style.css       tokeny, układ, komponenty, stany, tryb ciemny, widok mobilny
└── js/
    ├── config.js       tryb każdego modułu (mock / api), adres API, limity
    ├── icons.js        logo, ikony i ilustracje produktów (SVG)
    ├── api.js          klient HTTP, ApiError, normalizacja odpowiedzi
    ├── mock-api.js     symulacja backendu z małym katalogiem
    ├── recorder.js     nagrywanie mikrofonu (MediaRecorder) i poziom dźwięku
    ├── player.js       odtwarzanie odpowiedzi (plik z /api/tts albo syntezator przeglądarki)
    ├── ui.js           tworzenie i aktualizacja elementów widoku
    └── app.js          sterowanie rozmową i obsługa zdarzeń
```
