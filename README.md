# Asystent Zakupowy

Konwersacyjny asystent zakupowy działający w całości lokalnie: model językowy w [Ollama](https://ollama.com), rozpoznawanie mowy faster-whisper, synteza mowy Piper i baza wiedzy z wyszukiwaniem (RAG). Użytkownik mówi lub pisze, czego szuka, asystent dopytuje o brakujące szczegóły, proponuje konkretne modele z katalogu, odpowiada na pytania na podstawie poradników i zasad sklepu, a odpowiedzi może czytać na głos.

Przykładowa rozmowa:

> **Użytkownik:** Chcę słuchawki do 200 zł.
> **Asystent:** Jasne! Wolisz słuchawki douszne czy nauszne? I czy mają być bezprzewodowe?
> **Użytkownik:** Nauszne, bezprzewodowe, najlepiej czarne.
> **Asystent:** Mam trzy propozycje w Twoim budżecie: … *(karty produktów z ceną i krótkim uzasadnieniem)*

## Schemat blokowy interakcji użytkownika z systemem

Poniżej znajduje się schemat ogólny, który obejmuje wszystkie ścieżki interakcji, a dalej cztery warianty jej przebiegu. Wersje PNG i źródła Mermaid wszystkich schematów są w katalogu [`docs/`](docs/).

### Elementy schematów

| Symbol | Znaczenie | Przykłady |
|---|---|---|
| Owal (pomarańczowy) | Start / Koniec | otwarcie strony, wybór produktu, rezygnacja, przerwanie techniczne |
| Prostokąt (niebieski) | Proces wykonywany przez system | wysłanie wiadomości, aktualizacja sesji, filtrowanie, ranking |
| Prostokąt (fioletowy) | Proces wykonywany przez model językowy w Ollama | rozpoznanie intencji i wymagań, sformułowanie pytania, opis propozycji |
| Równoległobok (żółty) | Wejście / Wyjście | wiadomości użytkownika, pytania i odpowiedzi asystenta |
| Równoległobok (czerwony) | Wyjście sygnalizujące problem | brak wyników, błąd techniczny, przerwanie wyszukiwania |
| Romb (zielony) | Decyzja ze ścieżkami „Tak” / „Nie” | komplet parametrów, znalezienie produktów, akceptacja propozycji |
| Strzałka ciągła | Kolejność operacji i kierunek przepływu informacji | |
| Szara flaga i strzałka przerywana | Przejście do innego wariantu, opisanego na osobnym schemacie | „Rekomendacje (wariant 1)” |

### Schemat ogólny

```mermaid
flowchart TD
    START(["Start:<br/>użytkownik otwiera stronę asystenta"])
    GREET[/"Asystent wita się<br/>i pyta, czego szukasz"/]
    INPUT[/"Użytkownik wpisuje<br/>lub dyktuje wiadomość"/]
    V1{"Czy wiadomość<br/>jest poprawna?"}
    HINT[/"Podpowiedź z przykładowymi<br/>zapytaniami"/]
    SEND["Frontend wysyła wiadomość<br/>i pokazuje „Asystent pisze…”"]
    LLM["LLM (Ollama) rozpoznaje<br/>intencję i wymagania → JSON"]
    E1{"Czy system<br/>odpowiedział<br/>poprawnie?"}
    ERR[/"Komunikat o błędzie technicznym,<br/>historia rozmowy zachowana"/]
    R{"Czy użytkownik<br/>ponawia próbę?"}
    KERR(["Koniec: przerwanie<br/>z przyczyn technicznych"])
    Q{"Czy użytkownik<br/>chce zakończyć?"}
    BYE[/"Asystent żegna się<br/>i podsumowuje rozmowę"/]
    KUSER(["Koniec: rezygnacja<br/>użytkownika"])
    T{"Czy prośba dotyczy<br/>produktów<br/>z katalogu?"}
    OFF[/"Asystent wyjaśnia,<br/>w czym może pomóc"/]
    UPD["Backend aktualizuje profil<br/>wymagań w sesji"]
    D1{"Czy znane są<br/>kluczowe<br/>parametry?"}
    ASK["LLM formułuje pytanie<br/>o brakujące szczegóły"]
    OUTQ[/"Asystent pyta o szczegóły<br/>np. typ, kolor, rozmiar"/]
    SEARCH["Filtrowanie produktów<br/>w katalogu"]
    D2{"Czy znaleziono<br/>pasujące<br/>produkty?"}
    NORES[/"Brak wyników i propozycja<br/>zmiany kryteriów"/]
    RANK["Ranking i wybór<br/>3 najlepszych modeli"]
    DESC["LLM opisuje propozycje<br/>na podstawie katalogu"]
    SHOW[/"Karty produktów<br/>z uzasadnieniem"/]
    D3{"Czy użytkownik<br/>wybrał<br/>produkt?"}
    SUM[/"Podsumowanie wyboru:<br/>model, cena, parametry"/]
    D4{"Czy rozpocząć<br/>nowe<br/>wyszukiwanie?"}
    RESET["Wyczyszczenie<br/>profilu wymagań"]
    KOK(["Koniec: produkt wybrany"])

    START --> GREET --> INPUT --> V1
    V1 -- Nie --> HINT --> INPUT
    V1 -- Tak --> SEND --> LLM --> E1
    E1 -- Nie --> ERR --> R
    R -- Tak --> SEND
    R -- Nie --> KERR
    E1 -- Tak --> Q
    Q -- Tak --> BYE --> KUSER
    Q -- Nie --> T
    T -- Nie --> OFF --> INPUT
    T -- Tak --> UPD --> D1
    D1 -- Nie --> ASK --> OUTQ --> INPUT
    D1 -- Tak --> SEARCH --> D2
    D2 -- Nie --> NORES --> INPUT
    D2 -- Tak --> RANK --> DESC --> SHOW --> D3
    D3 -- Nie --> INPUT
    D3 -- Tak --> SUM --> D4
    D4 -- Tak --> RESET --> GREET
    D4 -- Nie --> KOK

    classDef term fill:#F6B26B,stroke:#B45F06,stroke-width:2px,color:#000
    classDef proc fill:#CFE2F3,stroke:#3D85C6,stroke-width:2px,color:#000
    classDef llm fill:#D9D2E9,stroke:#674EA7,stroke-width:2px,color:#000
    classDef io fill:#FFF2CC,stroke:#BF9000,stroke-width:2px,color:#000
    classDef dec fill:#D9EAD3,stroke:#6AA84F,stroke-width:2px,color:#000
    classDef err fill:#F4CCCC,stroke:#CC0000,stroke-width:2px,color:#000
    classDef ref fill:#EEEEEE,stroke:#999999,stroke-width:1px,stroke-dasharray:5 5,color:#555

    class START,KERR,KUSER,KOK term
    class SEND,UPD,SEARCH,RANK,RESET proc
    class LLM,ASK,DESC llm
    class GREET,INPUT,HINT,BYE,OFF,OUTQ,SHOW,SUM io
    class V1,E1,R,Q,T,D1,D2,D3,D4 dec
    class ERR,NORES err
```

[Wersja PNG](docs/schemat-blokowy.png)

### Opis przebiegu

1. **Rozpoczęcie interakcji.** Użytkownik otwiera stronę asystenta w przeglądarce. System tworzy nową sesję, a asystent wita się i pyta, czego użytkownik szuka.
2. **Dane wejściowe.** Użytkownik wpisuje wiadomość lub dyktuje ją po kliknięciu przycisku mikrofonu. Przekazuje w ten sposób rodzaj produktu, budżet, preferencje (np. typ, kolor, rozmiar) oraz odpowiedzi na pytania asystenta. Poza tym steruje rozmową przyciskami: „Wybieram” przy produkcie, „Zakończ rozmowę”, „Nowa rozmowa” i „Spróbuj ponownie”.
3. **Przetwarzanie danych.** Kolejne operacje to: sprawdzenie wiadomości we frontendzie, przesłanie jej do backendu, rozpoznanie intencji i wymagań przez model w Ollama (odpowiedź w formacie JSON sprawdzana przez Pydantic), aktualizacja profilu wymagań w sesji, filtrowanie katalogu, ranking i wybór 3 najlepszych modeli, a na końcu opis propozycji przez model wyłącznie na podstawie danych z katalogu.
4. **Warunki decyzyjne.**

   | Decyzja | „Tak” | „Nie” |
   |---|---|---|
   | Czy wiadomość jest poprawna? (niepusta, do 500 znaków, mowa rozpoznana) | wysłanie do backendu | podpowiedź i ponowne wpisanie (wariant 3) |
   | Czy system odpowiedział poprawnie? | dalsza analiza | komunikat o błędzie technicznym (wariant 4) |
   | Czy użytkownik ponawia próbę? | ponowne wysłanie tej samej wiadomości | koniec z przyczyn technicznych |
   | Czy użytkownik chce zakończyć? | pożegnanie i podsumowanie (wariant 2) | dalsza analiza |
   | Czy prośba dotyczy produktów z katalogu? | aktualizacja profilu wymagań | wyjaśnienie, w czym asystent może pomóc (wariant 3) |
   | Czy znane są kluczowe parametry? | wyszukiwanie produktów | pytanie o brakujące szczegóły |
   | Czy znaleziono pasujące produkty? | ranking i rekomendacje | propozycja złagodzenia kryteriów |
   | Czy użytkownik wybrał produkt? | podsumowanie wyboru | zmiana wymagań i dalsza rozmowa |
   | Czy rozpocząć nowe wyszukiwanie? | wyczyszczenie profilu i nowe powitanie | koniec z wybranym produktem |

5. **Informacja zwrotna.** Użytkownik przez cały czas widzi stan systemu:
   - wskaźnik „Asystent pisze…” podczas przetwarzania, a przy dyktowaniu sygnalizację nasłuchiwania mikrofonu;
   - panel „Twoje wymagania” z aktualnym profilem (np. kategoria: słuchawki, budżet: do 200 zł, typ: ?), dzięki któremu widać, co asystent już zrozumiał i o co jeszcze zapyta;
   - pytania asystenta, karty produktów z uzasadnieniem oraz podsumowanie wyboru;
   - komunikaty o niezrozumiałej wiadomości, braku wyników lub błędzie technicznym, zawsze z informacją, co można zrobić dalej.
6. **Zakończenie interakcji.** Rozmowa kończy się na jeden z trzech sposobów: wyborem produktu (wynikiem jest podsumowanie z modelem, ceną i parametrami), rezygnacją użytkownika albo przerwaniem z przyczyn technicznych. Po wyborze produktu asystent sam proponuje nowe wyszukiwanie, a w pozostałych przypadkach proces można rozpocząć ponownie przyciskiem „Nowa rozmowa” lub „Spróbuj ponownie”.

## Walidacja i scenariusze skrajne

### Obsługa błędów

| Miejsce | Możliwy problem | Reakcja systemu |
|---|---|---|
| Frontend | pusta lub zbyt długa wiadomość, nierozpoznana mowa, brak zgody na mikrofon | wiadomość nie jest wysyłana; podpowiedź i możliwość wpisania tekstu |
| Połączenie frontend ↔ backend | serwer nie działa, brak sieci, przekroczony czas odpowiedzi | komunikat „Brak połączenia z serwerem”, wpisana wiadomość nie znika, przycisk „Spróbuj ponownie” |
| Połączenie backend ↔ Ollama | Ollama nie jest uruchomiona, model nie jest pobrany, odpowiedź trwa ponad 30 s | do 2 ponowień, następnie zapis w logach i komunikat o chwilowej niedostępności |
| Odpowiedź modelu | niepoprawny JSON, nieistniejąca kategoria lub wartość | walidacja Pydantic i ponowienie zapytania z opisem błędu; nieznane wartości są odrzucane |
| Wyszukiwanie | brak produktów spełniających kryteria | pokazanie najbliższej dostępnej opcji i propozycja złagodzenia kryteriów |
| Sesja | brak aktywności przez 30 minut lub zamknięcie karty | sesja wygasa, dane rozmowy są usuwane |

### Alternatywne ścieżki

- **Prośba spoza zakresu** („Jaka jutro pogoda?”, „Szukam lodówki”): asystent wyjaśnia, w jakich kategoriach może pomóc. Po trzeciej nieudanej próbie z rzędu przerywa wyszukiwanie i proponuje rozpoczęcie od nowa. Licznik zeruje się po każdej poprawnej wiadomości (wariant 3).
- **Odpowiedź „nie wiem” lub „obojętnie”**: parametr zostaje oznaczony jako dowolny i asystent nie pyta o niego ponownie.
- **Zbyt wiele pytań**: po trzech dopytaniach asystent przedstawia propozycje na podstawie tego, co już wie, zamiast pytać dalej.
- **Zmiana zdania w trakcie rozmowy** („jednak do 300 zł”, „a coś tańszego?”): nowa informacja nadpisuje wcześniejszą w profilu wymagań i wyszukiwanie odbywa się ponownie.
- **Rezygnacja** słowami lub przyciskiem „Zakończ rozmowę” (wariant 2).

## Warianty przebiegu interakcji

Każdy wariant pokazuje jedną ścieżkę przez system. Gałęzie prowadzące do innych wariantów są oznaczone szarą flagą i strzałką przerywaną.

### Wariant 1: przebieg prawidłowy

Użytkownik szuka słuchawek, odpowiada na jedno pytanie i wybiera jedną z proponowanych opcji.

1. Użytkownik otwiera stronę, a asystent się wita.
2. Użytkownik pisze „Chcę słuchawki do 200 zł”. Model rozpoznaje kategorię i budżet, ale brakuje typu słuchawek i rodzaju łączności.
3. Asystent pyta: „Douszne czy nauszne? Przewodowe czy bezprzewodowe?”, a użytkownik odpowiada: „Nauszne, bezprzewodowe, czarne”.
4. Profil wymagań jest kompletny, więc system filtruje katalog i wybiera 3 najlepsze modele, które model językowy opisuje na podstawie danych z katalogu.
5. Użytkownik klika „Wybieram” przy jednym z produktów i otrzymuje podsumowanie: model, cenę i najważniejsze parametry.
6. Asystent pyta, czy rozpocząć nowe wyszukiwanie. Użytkownik odmawia i interakcja kończy się sukcesem.

Sprawdzenie poprawności wiadomości i odpowiedzi modelu kończy się w tym wariancie wynikiem pozytywnym, dlatego dla czytelności pominięto je na schemacie (pełna wersja: schemat ogólny).

```mermaid
flowchart TD
    START(["Start:<br/>użytkownik otwiera stronę asystenta"])
    GREET[/"Asystent wita się<br/>i pyta, czego szukasz"/]
    IN1[/"Użytkownik:<br/>„Chcę słuchawki do 200 zł”"/]
    SEND["Frontend wysyła wiadomość<br/>i pokazuje „Asystent pisze…”"]
    LLM["LLM (Ollama) wyodrębnia<br/>wymagania → JSON"]
    UPD["Backend aktualizuje profil<br/>wymagań w sesji"]
    D1{"Czy znane są<br/>kluczowe<br/>parametry?"}
    ASK["LLM formułuje pytanie<br/>o brakujące szczegóły"]
    OUTQ[/"Asystent: „Douszne czy nauszne?<br/>Przewodowe czy bezprzewodowe?”"/]
    IN2[/"Użytkownik: „Nauszne,<br/>bezprzewodowe, czarne”"/]
    SEARCH["Filtrowanie produktów<br/>w katalogu"]
    D2{"Czy znaleziono<br/>pasujące<br/>produkty?"}
    W3>"Wariant 3"]
    RANK["Ranking i wybór<br/>3 najlepszych modeli"]
    DESC["LLM opisuje propozycje<br/>na podstawie katalogu"]
    SHOW[/"Karty 3 produktów<br/>z ceną i uzasadnieniem"/]
    D3{"Czy użytkownik<br/>wybrał<br/>produkt?"}
    ALT>"Zmiana wymagań<br/>(ścieżka alternatywna)"]
    SUM[/"Podsumowanie wyboru:<br/>model, cena, parametry"/]
    D4{"Czy rozpocząć<br/>nowe<br/>wyszukiwanie?"}
    RESET["Wyczyszczenie<br/>profilu wymagań"]
    KOK(["Koniec: produkt wybrany"])

    START --> GREET --> IN1 --> SEND --> LLM --> UPD --> D1
    D1 -- Nie --> ASK --> OUTQ --> IN2 --> SEND
    D1 -- Tak --> SEARCH --> D2
    D2 -. Nie .-> W3
    D2 -- Tak --> RANK --> DESC --> SHOW --> D3
    D3 -. Nie .-> ALT
    D3 -- Tak --> SUM --> D4
    D4 -- Tak --> RESET --> GREET
    D4 -- Nie --> KOK

    classDef term fill:#F6B26B,stroke:#B45F06,stroke-width:2px,color:#000
    classDef proc fill:#CFE2F3,stroke:#3D85C6,stroke-width:2px,color:#000
    classDef llm fill:#D9D2E9,stroke:#674EA7,stroke-width:2px,color:#000
    classDef io fill:#FFF2CC,stroke:#BF9000,stroke-width:2px,color:#000
    classDef dec fill:#D9EAD3,stroke:#6AA84F,stroke-width:2px,color:#000
    classDef err fill:#F4CCCC,stroke:#CC0000,stroke-width:2px,color:#000
    classDef ref fill:#EEEEEE,stroke:#999999,stroke-width:1px,stroke-dasharray:5 5,color:#555

    class START,KOK term
    class SEND,UPD,SEARCH,RANK,RESET proc
    class LLM,ASK,DESC llm
    class GREET,IN1,OUTQ,IN2,SHOW,SUM io
    class D1,D2,D3,D4 dec
    class W3,ALT ref
```

[Wersja PNG](docs/wariant-1-prawidlowy.png)

### Wariant 2: przerwanie przez użytkownika – świadome zakończenie

Użytkownik rozpoczyna rozmowę, ale w jej trakcie rezygnuje.

1. Użytkownik pisze „Szukam laptopa do nauki”, a asystent pyta o budżet.
2. Użytkownik może zakończyć rozmowę na trzy sposoby:
   - kliknąć „Zakończ rozmowę”, co kończy rozmowę od razu, bez analizy przez model;
   - napisać np. „Jednak rezygnuję” lub „Dziękuję, to wszystko”, a model rozpozna intencję zakończenia;
   - nie odpowiadać lub zamknąć kartę, a wtedy po 30 minutach bez aktywności sesja wygasa.
3. W dwóch pierwszych przypadkach asystent potwierdza zakończenie i podsumowuje zebrane dotąd wymagania, a następnie sesja jest usuwana.
4. Przycisk „Nowa rozmowa” pozwala rozpocząć proces od nowa.

```mermaid
flowchart TD
    START(["Start:<br/>użytkownik otwiera stronę asystenta"])
    GREET[/"Asystent wita się<br/>i pyta, czego szukasz"/]
    IN1[/"Użytkownik:<br/>„Szukam laptopa do nauki”"/]
    PROC["Analiza wiadomości<br/>i aktualizacja profilu wymagań"]
    OUTQ[/"Asystent: „Jaki masz budżet?”"/]
    A{"Czy użytkownik<br/>odpowiada w ciągu<br/>30 minut?"}
    EXP["Sesja wygasa,<br/>dane rozmowy usunięte"]
    KEXP(["Koniec: brak aktywności<br/>lub zamknięta karta"])
    IN2[/"Użytkownik pisze „Jednak rezygnuję”<br/>lub klika „Zakończ rozmowę”"/]
    B{"Czy kliknięto<br/>„Zakończ<br/>rozmowę”?"}
    SEND["Frontend wysyła wiadomość"]
    LLM["LLM (Ollama) rozpoznaje<br/>intencję wiadomości"]
    Q{"Czy użytkownik<br/>chce zakończyć?"}
    W1>"Kontynuacja rozmowy<br/>(wariant 1)"]
    BYE[/"Asystent potwierdza zakończenie<br/>i podsumowuje zebrane wymagania"/]
    CLEAR["Usunięcie sesji<br/>i profilu wymagań"]
    K(["Koniec: rezygnacja użytkownika,<br/>dostępny przycisk „Nowa rozmowa”"])

    START --> GREET --> IN1 --> PROC --> OUTQ --> A
    A -- Nie --> EXP --> KEXP
    A -- Tak --> IN2 --> B
    B -- Tak --> BYE
    B -- Nie --> SEND --> LLM --> Q
    Q -. Nie .-> W1
    Q -- Tak --> BYE --> CLEAR --> K

    classDef term fill:#F6B26B,stroke:#B45F06,stroke-width:2px,color:#000
    classDef proc fill:#CFE2F3,stroke:#3D85C6,stroke-width:2px,color:#000
    classDef llm fill:#D9D2E9,stroke:#674EA7,stroke-width:2px,color:#000
    classDef io fill:#FFF2CC,stroke:#BF9000,stroke-width:2px,color:#000
    classDef dec fill:#D9EAD3,stroke:#6AA84F,stroke-width:2px,color:#000
    classDef err fill:#F4CCCC,stroke:#CC0000,stroke-width:2px,color:#000
    classDef ref fill:#EEEEEE,stroke:#999999,stroke-width:1px,stroke-dasharray:5 5,color:#555

    class START,KEXP,K term
    class PROC,EXP,SEND,CLEAR proc
    class LLM llm
    class GREET,IN1,OUTQ,IN2,BYE io
    class A,B,Q dec
    class W1 ref
```

[Wersja PNG](docs/wariant-2-rezygnacja.png)

### Wariant 3: przerwanie przez użytkownika – nieprawidłowe dane lub nieoczekiwane działanie

Użytkownik wysyła wiadomości, których system nie może obsłużyć w zwykły sposób.

1. **Niepoprawna wiadomość** (pusta, dłuższa niż 500 znaków, nierozpoznana mowa): frontend jej nie wysyła.
2. **Prośba spoza zakresu** („Jaka jutro pogoda?”, „Szukam lodówki”): model rozpoznaje, że nie dotyczy ona produktów z katalogu.
3. W obu przypadkach system zwiększa licznik nieudanych prób. Przy pierwszej i drugiej próbie asystent wyjaśnia, czego nie zrozumiał, i podaje przykładowe zapytania. Przy trzeciej próbie z rzędu przerywa wyszukiwanie i proponuje rozpoczęcie od nowa.
4. **Nierealne wymagania** („słuchawki do 5 zł”): wiadomość jest poprawna, ale filtrowanie nie zwraca wyników, więc asystent pokazuje najbliższą dostępną opcję i proponuje zmianę kryteriów.
5. **Odpowiedź „nie wiem”**: parametr zostaje oznaczony jako dowolny, więc rozmowa nie utyka na tym samym pytaniu.

Gdy użytkownik poprawi wiadomość, rozmowa wraca na ścieżkę z wariantu 1.

```mermaid
flowchart TD
    START(["Start:<br/>użytkownik otwiera stronę asystenta"])
    GREET[/"Asystent wita się<br/>i pyta, czego szukasz"/]
    IN[/"Użytkownik wpisuje<br/>lub dyktuje wiadomość"/]
    V{"Czy wiadomość<br/>jest poprawna?"}
    SEND["Frontend wysyła wiadomość"]
    LLM["LLM (Ollama) rozpoznaje<br/>intencję i wymagania"]
    T{"Czy prośba dotyczy<br/>produktów<br/>z katalogu?"}
    CNT["Zwiększenie licznika<br/>nieudanych prób"]
    L{"Czy to 3. nieudana<br/>próba z rzędu?"}
    HINT[/"Asystent wyjaśnia, czego nie zrozumiał,<br/>i podaje przykładowe zapytania"/]
    STOP[/"Asystent przerywa wyszukiwanie<br/>i proponuje rozpoczęcie od nowa"/]
    K(["Koniec: przerwanie<br/>z powodu błędnych danych"])
    UPD["Aktualizacja profilu wymagań<br/>(„nie wiem” = parametr dowolny)"]
    D1{"Czy znane są<br/>kluczowe<br/>parametry?"}
    W1A>"Pytanie o szczegóły<br/>(wariant 1)"]
    SEARCH["Filtrowanie produktów<br/>w katalogu"]
    D2{"Czy znaleziono<br/>pasujące<br/>produkty?"}
    NORES[/"Asystent: „Nie mam słuchawek do 5 zł.<br/>Najtańsze kosztują 49 zł – pokazać?”"/]
    W1B>"Rekomendacje<br/>(wariant 1)"]

    START --> GREET --> IN --> V
    V -- Nie --> CNT
    V -- Tak --> SEND --> LLM --> T
    T -- Nie --> CNT
    CNT --> L
    L -- Nie --> HINT --> IN
    L -- Tak --> STOP --> K
    T -- Tak --> UPD --> D1
    D1 -. Nie .-> W1A
    D1 -- Tak --> SEARCH --> D2
    D2 -- Nie --> NORES --> IN
    D2 -. Tak .-> W1B

    classDef term fill:#F6B26B,stroke:#B45F06,stroke-width:2px,color:#000
    classDef proc fill:#CFE2F3,stroke:#3D85C6,stroke-width:2px,color:#000
    classDef llm fill:#D9D2E9,stroke:#674EA7,stroke-width:2px,color:#000
    classDef io fill:#FFF2CC,stroke:#BF9000,stroke-width:2px,color:#000
    classDef dec fill:#D9EAD3,stroke:#6AA84F,stroke-width:2px,color:#000
    classDef err fill:#F4CCCC,stroke:#CC0000,stroke-width:2px,color:#000
    classDef ref fill:#EEEEEE,stroke:#999999,stroke-width:1px,stroke-dasharray:5 5,color:#555

    class START,K term
    class SEND,CNT,UPD,SEARCH proc
    class LLM llm
    class GREET,IN,HINT io
    class V,T,L,D1,D2 dec
    class STOP,NORES err
    class W1A,W1B ref
```

[Wersja PNG](docs/wariant-3-bledne-dane.png)

### Wariant 4: błąd systemu

Przetwarzanie zostaje przerwane z przyczyn technicznych.

1. Użytkownik wysyła wiadomość, a frontend pokazuje „Asystent pisze…”.
2. **Backend nie odpowiada** (serwer wyłączony, brak sieci): frontend pokazuje komunikat „Brak połączenia z serwerem”.
3. **Ollama nie odpowiada lub zwraca błędne dane** (usługa nie jest uruchomiona, model nie jest pobrany, przekroczony limit 30 s, niepoprawny JSON): backend ponawia zapytanie do 2 razy, dołączając opis błędu. Jeśli to nie pomoże, zapisuje błąd w logach, a użytkownik widzi komunikat „Asystent jest chwilowo niedostępny”.
4. W obu przypadkach historia rozmowy i profil wymagań zostają zachowane. Użytkownik może kliknąć „Spróbuj ponownie”, aby wysłać tę samą wiadomość jeszcze raz, albo zrezygnować, co kończy interakcję.

```mermaid
flowchart TD
    START(["Start:<br/>użytkownik otwiera stronę asystenta"])
    GREET[/"Asystent wita się<br/>i pyta, czego szukasz"/]
    IN[/"Użytkownik wysyła wiadomość"/]
    SEND["Frontend wysyła żądanie<br/>i pokazuje „Asystent pisze…”"]
    B{"Czy backend<br/>odpowiada?"}
    NET[/"Komunikat: „Brak połączenia<br/>z serwerem”"/]
    CALL["Backend wysyła zapytanie<br/>do Ollama (limit 30 s)"]
    O{"Czy model<br/>odpowiedział w czasie<br/>poprawnym JSON-em?"}
    W1>"Dalsza analiza<br/>(wariant 1)"]
    L{"Czy wykonano już<br/>2 ponowienia?"}
    RETRY["Ponowienie zapytania<br/>z informacją o błędzie"]
    LOG["Zapis błędu w logach"]
    ERR[/"Komunikat: „Asystent jest chwilowo<br/>niedostępny”, historia zachowana"/]
    R{"Czy użytkownik<br/>klika „Spróbuj<br/>ponownie”?"}
    K(["Koniec: przerwanie<br/>z przyczyn technicznych"])

    START --> GREET --> IN --> SEND --> B
    B -- Nie --> NET --> R
    B -- Tak --> CALL --> O
    O -. Tak .-> W1
    O -- Nie --> L
    L -- Nie --> RETRY --> CALL
    L -- Tak --> LOG --> ERR --> R
    R -- Tak --> SEND
    R -- Nie --> K

    classDef term fill:#F6B26B,stroke:#B45F06,stroke-width:2px,color:#000
    classDef proc fill:#CFE2F3,stroke:#3D85C6,stroke-width:2px,color:#000
    classDef llm fill:#D9D2E9,stroke:#674EA7,stroke-width:2px,color:#000
    classDef io fill:#FFF2CC,stroke:#BF9000,stroke-width:2px,color:#000
    classDef dec fill:#D9EAD3,stroke:#6AA84F,stroke-width:2px,color:#000
    classDef err fill:#F4CCCC,stroke:#CC0000,stroke-width:2px,color:#000
    classDef ref fill:#EEEEEE,stroke:#999999,stroke-width:1px,stroke-dasharray:5 5,color:#555

    class START,K term
    class SEND,CALL,RETRY,LOG proc
    class GREET,IN io
    class B,O,L,R dec
    class NET,ERR err
    class W1 ref
```

[Wersja PNG](docs/wariant-4-blad-systemu.png)

## Interfejs graficzny

Interfejs to aplikacja webowa w katalogu [`frontend/`](frontend/). Działa od razu w trybie demonstracyjnym, w którym odpowiedzi backendu są symulowane w przeglądarce: wystarczy otworzyć `frontend/index.html` (z `?debug=1` pojawia się panel symulacji błędów). Opis struktury, hierarchii wizualnej, zasad Gestalt, komponentów, stanów i integracji: [`docs/interfejs.md`](docs/interfejs.md).

![Interfejs asystenta: rekomendacje](docs/interfejs/03-propozycje.png)

## Architektura i technologie

```mermaid
%%{init: {"flowchart": {"nodeSpacing": 70, "rankSpacing": 70}}}%%
flowchart TB
    U(["Użytkownik"]) <--> FE["Interfejs w przeglądarce"]
    FE -- "nagranie" --> STT["/api/stt<br/>audio.py + faster-whisper"]
    STT -- "tekst" --> FE
    FE -- "wiadomość" --> CHAT["/api/chat<br/>menedżer dialogu"]
    CHAT -- "odpowiedź" --> FE
    FE -- "do odczytu" --> TTS["/api/tts<br/>normalizacja + Piper"]
    TTS -- "WAV" --> FE
    CHAT <--> RAG["RAG<br/>baza wiedzy + bge-m3"]
    CHAT <--> LLM["Ollama<br/>model językowy"]
    CHAT <--> REC["rekomender<br/>katalog produktów"]
```

Przeglądarka prowadzi przepływ: nagrywa wypowiedź, wysyła ją do rozpoznania, przekazuje tekst do czatu, a odpowiedź pokazuje i (jeśli użytkownik chce) wysyła do syntezy mowy. Każdy moduł ma w interfejsie osobny tryb `mock` / `api`, więc można go rozwijać i pokazywać niezależnie od pozostałych.

| Warstwa | Technologia | Rola | Lab |
|---|---|---|---|
| Interfejs | HTML, CSS, JavaScript (bez frameworka), serwowany przez FastAPI | rozmowa, nagrywanie, odtwarzanie, karty produktów, paragon wymagań | 5 |
| Rozpoznawanie mowy | MediaRecorder w przeglądarce, PyAV i numpy w Pythonie, faster-whisper (model `small`, język `pl`) | zamiana wypowiedzi na tekst | 6 |
| Synteza mowy | Piper (głosy `pl_PL-gosia-medium`, `pl_PL-darkman-medium`), `num2words` do normalizacji | czytanie odpowiedzi na głos | 7 |
| Model językowy | Ollama + `qwen2.5:7b` (słabsze komputery: `llama3.2:3b`; do porównania Bielik od SpeakLeash) | rozmowa, wyodrębnianie wymagań, opis propozycji, odpowiedzi z bazy wiedzy | 8 |
| Katalog i rekomendacje | `products.json`, `categories.json`, własny moduł w Pythonie | filtrowanie, punktacja, wybór top 3 | 8 |
| Baza wiedzy (RAG) | poradniki Markdown, zasady sklepu TXT, opisy produktów JSON; wektory `bge-m3` z Ollama, wyszukiwanie numpy | odpowiedzi na pytania na podstawie dokumentów ze źródłami | 9 |
| Backend | Python 3.11+, FastAPI, Pydantic | API, sesje, walidacja, obsługa błędów | 6–10 |
| Testy | pytest, Playwright | testy modułów, integracyjne i funkcjonalne | 6–10 |

**Zasada projektu: model rozmawia, kod liczy.** Model językowy nie wybiera produktów i nie zna cen z pamięci, bo mógłby je wymyślić. Jego zadania to zrozumienie wypowiedzi, zadawanie pytań i opisanie gotowych wyników. Produkty wybiera deterministyczny kod na podstawie katalogu, a na pytania o wiedzę model odpowiada tylko na podstawie fragmentów znalezionych w bazie wiedzy i podaje ich źródła. Gdy baza nie zawiera odpowiedzi, asystent mówi to wprost.

Rozpoznawanie wymagań korzysta z trybu structured outputs w Ollama: do zapytania przekazywany jest schemat JSON (`format=Requirements.model_json_schema()`), a odpowiedź jest walidowana przez Pydantic.

### Kontrakt API (wspólny dla obu osób)

Ustalony na początku, żeby frontend i backend mogły powstawać równolegle. Symulacja w `frontend/js/mock-api.js` zwraca odpowiedzi dokładnie w tym formacie.

#### `POST /api/chat`

```json
{ "session_id": "a1b2c3", "message": "Chcę słuchawki do 200 zł" }
```

Odpowiedź:

```json
{
  "reply": "Wolisz słuchawki douszne czy nauszne?",
  "state": "asking",
  "requirements": {
    "category": "sluchawki",
    "budget_max": 200,
    "attributes": { "typ": null, "lacznosc": null, "kolor": null }
  },
  "products": [],
  "sources": []
}
```

Pole `state` przyjmuje wartości:

- `asking`: asystent dopytuje o szczegóły,
- `recommending`: w `products` są propozycje (pola `id`, `name`, `price`, `attributes`, `reason`),
- `answering`: odpowiedź na pytanie o wiedzę, w `sources` są fragmenty bazy wiedzy (`title`, `section`, `path`),
- `no_results`: brak pasujących produktów,
- `out_of_scope`: wiadomość spoza zakresu lub niezrozumiała,
- `selected`: użytkownik wybrał produkt,
- `ended`: rozmowa zakończona.

Pola opcjonalne, z których korzysta interfejs: `missing` (brakujące parametry), `asking_about` (parametry, o które asystent właśnie pyta), `suggestions` (gotowe odpowiedzi), `selected_product`, `end_reason` (`user` lub `failed_attempts`), `timings` (czasy etapów w ms) oraz w produktach `image`, `rating`, `features` i `category`. Wartość `"dowolny"` w `attributes` oznacza odpowiedź „nie wiem”. Szczegóły: [`docs/interfejs.md`](docs/interfejs.md#7-integracja-z-pozostałymi-modułami).

Wybór produktu to to samo żądanie z polem `selected_product_id` zamiast `message`. Przycisk „Zakończ rozmowę” wywołuje `DELETE /api/session/{session_id}`.

#### `POST /api/stt`

Formularz `multipart/form-data` z polem `audio` (webm, ogg, wav lub mp3, do 5 MB i 30 s). Odpowiedź:

```json
{ "text": "Chcę słuchawki do dwustu złotych.", "language": "pl", "confidence": 0.94, "duration_s": 2.8, "processing_ms": 1450 }
```

#### `POST /api/tts`

```json
{ "text": "Mam trzy propozycje w Twoim budżecie.", "voice": "pl_PL-gosia-medium", "speed": 1.0 }
```

Odpowiedź: `{"audio_url": "/audio/3f9c….wav", "duration_s": 2.1, "cached": false}`; plik pobiera się przez `GET /audio/{plik}`.

#### `GET /health`

Stan modułów: `{"stt": "ready", "tts": "ready", "llm": "ready", "rag": "loading"}` (wartości `ready`, `loading`, `unavailable`).

#### Błędy

Każdy błąd ma treść `{"error": "<kod>", "detail": "<opis>"}`.

| HTTP | Kod | Kiedy |
|---|---|---|
| 422 | `audio_invalid`, `audio_too_short`, `audio_too_long`, `no_speech` | nagranie uszkodzone, za krótkie, za długie albo bez mowy |
| 422 | `text_empty`, `text_too_long` | zły tekst do syntezy (limit 1000 znaków) |
| 404 | `session_expired` | sesja wygasła po 30 minutach bez aktywności |
| 503 | `llm_unavailable`, `stt_unavailable`, `tts_unavailable` | model nie odpowiada lub nie jest załadowany, mimo ponowień |

### Struktura repozytorium

```
asystent-zakupowy/
├── README.md
├── docs/                      plan, schematy blokowe, opisy modułów i zrzuty
├── frontend/                  interfejs (index.html, css/, js/)                 (B)
├── backend/
│   ├── app/
│   │   ├── main.py            endpointy FastAPI, serwowanie frontendu           (A)
│   │   ├── config.py          ustawienia z .env                                 (A)
│   │   ├── schemas.py         modele Pydantic                               (A + B)
│   │   ├── audio.py           dekodowanie i walidacja nagrań                    (B)
│   │   ├── stt.py             faster-whisper                                    (A)
│   │   ├── text_normalize.py  liczby i skróty słownie przed syntezą             (B)
│   │   ├── tts.py             Piper, zapis i pamięć podręczna plików            (A)
│   │   ├── llm.py, prompts.py klient Ollama i instrukcje systemowe              (A)
│   │   ├── dialog.py          menedżer rozmowy i sesje                          (A)
│   │   ├── recommender.py     filtrowanie i ranking                             (B)
│   │   └── rag/               loaders.py, chunking.py (B); embeddings.py, index.py, retriever.py (A)
│   ├── data/                  products.json, categories.json                    (B)
│   ├── knowledge/             poradniki, zasady sklepu, słownik pojęć           (B)
│   ├── scripts/               pobieranie głosów, budowa indeksu, ewaluacje  (A + B)
│   ├── tests/                                                               (A + B)
│   └── requirements.txt
└── .gitignore                 modele, nagrania, pamięć podręczna TTS, indeks RAG
```

Każda osoba pracuje głównie we „własnych” plikach, więc konflikty przy scalaniu są rzadkie.

## Plan prac i podział zadań

Szczegółowy plan z zakresem każdego zadania, kryteriami ukończenia, zależnościami i przypisaniem wymagań z zajęć do zadań: [`docs/plan.md`](docs/plan.md). Laboratoria są kamieniami milowymi (milestones) na GitHubie, a zadania osobnymi issues.

| Lab | Temat | Termin | Osoba A (Bimek2137) | Osoba B (Beloiswhite) | Wspólnie | Status |
|---|---|---|---|---|---|---|
| 5 | [Interfejs graficzny](docs/plan.md#laboratorium-5-interfejs-graficzny) | 16.12.2026 (śr) | – | interfejs z symulacją backendu | – | gotowe |
| 6 | [Rozpoznawanie mowy (STT)](docs/plan.md#laboratorium-6-rozpoznawanie-mowy-stt) | 22.12.2026 (wt) | szkielet backendu, faster-whisper, `/api/stt` | nagrywanie w interfejsie, przetwarzanie audio w Pythonie | testy WER, wybór modelu | do zrobienia |
| 7 | [Synteza mowy (TTS)](docs/plan.md#laboratorium-7-synteza-mowy-tts) | 10.01.2027 (nd) | Piper, `/api/tts`, zapis plików | normalizacja tekstu, odtwarzanie w interfejsie | – | do zrobienia |
| 8 | [Lokalny model językowy (LLM)](docs/plan.md#laboratorium-8-lokalny-model-językowy-llm) | 17.01.2027 (nd) | klient Ollama, prompty, menedżer dialogu, testy jakości | katalog, rekomender, integracja interfejsu, zestaw testowy | – | do zrobienia |
| 9 | [Baza wiedzy i RAG](docs/plan.md#laboratorium-9-baza-wiedzy-i-rag) | 24.01.2027 (nd) | indeks i wyszukiwanie, integracja z LLM | dokumenty, odczyt i chunking, źródła w interfejsie | testy RAG | do zrobienia |
| 10 | [Integracja modułów](docs/plan.md#laboratorium-10-integracja-modułów) | 31.01.2027 (nd) | testy integracyjne, stabilność, pomiary | testy E2E, schematy, dokumentacja | poprawki, raport, prezentacja | do zrobienia |

Przed laboratoriami zrealizowano projekt interakcji: [schemat blokowy](#schemat-blokowy-interakcji-użytkownika-z-systemem), [obsługę błędów](#walidacja-i-scenariusze-skrajne) i [cztery warianty przebiegu](#warianty-przebiegu-interakcji).

### Zasady pracy z repozytorium

- Gałąź `main` zawiera tylko działający kod; każde zadanie powstaje na osobnej gałęzi `feature/<id>-<nazwa>`, np. `feature/l6-b2-audio`.
- Zmiany trafiają do `main` przez pull request z `Closes #<numer>`, który przegląda druga osoba.
- Każda osoba commituje ze swojego konta GitHub; issues mają etykietę `osoba-a` lub `osoba-b` i kamień milowy swojego laboratorium.

## Uruchomienie

Sam interfejs w trybie demonstracyjnym: otwórz `frontend/index.html` w przeglądarce.

Całość z backendem (w przygotowaniu, Windows / PowerShell):

```powershell
ollama pull qwen2.5:7b
ollama pull bge-m3
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python scripts/download_voices.py
python scripts/build_index.py
uvicorn app.main:app --reload
```

Następnie otwórz `http://localhost:8000`. Model faster-whisper pobiera się automatycznie przy pierwszym uruchomieniu.
