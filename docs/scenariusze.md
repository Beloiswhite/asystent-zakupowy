# Scenariusze demonstracyjne

Każdy scenariusz odpowiada jednemu wariantowi schematu z README. Działają w trybie demonstracyjnym (`http://localhost:8080/?debug=1`) i z backendem (`http://localhost:8000/?mode=api&debug=1`). Testy automatyczne tych samych ścieżek: `tests/e2e/test_warianty.py`.

## Wariant 1: przebieg prawidłowy (głos)

1. W panelu „Głos asystenta” włącz „Czytaj odpowiedzi na głos”.
2. Naciśnij mikrofon, powiedz „Chcę słuchawki do 200 zł”, naciśnij mikrofon ponownie. Pokaż pasek nagrywania (czas, poziom dźwięku), stan „Rozpoznaję mowę…” i tekst w polu.
3. Naciśnij „Wyślij”. Pokaż pytanie asystenta, jego odczyt na głos i paragon z wyróżnionymi brakującymi parametrami.
4. Kliknij podpowiedź „Nauszne, bezprzewodowe” albo powiedz „Nauszne, bezprzewodowe, czarne”. Pokaż trzy karty produktów, uzasadnienie i rozwijany opis.
5. Kliknij „Wybieram” przy pierwszej karcie: karta wyboru i pieczątka „Wybrano” na paragonie.
6. Kliknij „Zakończ”.

## Wariant 2: świadome zakończenie

1. Napisz „Szukam laptopa do nauki”.
2. Kliknij „Zakończ rozmowę” pod paragonem, pokaż okno potwierdzenia, potwierdź. Pole wiadomości zastępuje pasek „Nowa rozmowa”.
3. Druga wersja: napisz „Jednak rezygnuję”.
4. Trzecia wersja: w panelu testowym kliknij „Wygaś sesję” i wyślij wiadomość: komunikat o wygaśnięciu sesji po 30 minutach.

## Wariant 3: nieprawidłowe dane

1. Naciśnij „Wyślij” przy pustym polu: podpowiedź pod polem.
2. Naciśnij mikrofon i od razu naciśnij go ponownie: „Nagranie było za krótkie”. W panelu testowym zaznacz „Brak mowy w nagraniu” i nagraj: „Nie usłyszałem mowy”.
3. Napisz „Słuchawki douszne przewodowe do 20 zł”: ostrzeżenie o braku wyników i propozycja podniesienia budżetu do 49 zł; kliknij ją.
4. Napisz „Ile kosztuje wymiana ekranu w laptopie?”: asystent mówi, że nie ma tej informacji. Napisz „Ile mam dni na zwrot?”: odpowiedź ze źródłem „Zwroty”.
5. Nowa rozmowa: trzy razy wiadomość spoza zakresu („Jaka jutro będzie pogoda?”, „abc”, „xyz”): wyszukiwanie przerwane.

## Wariant 4: błąd systemu

1. W panelu testowym zaznacz „Brak połączenia z serwerem” i wyślij wiadomość: komunikat, stan w nagłówku i oznaczenie „Nie wysłano”. Odznacz i kliknij „Spróbuj ponownie”.
2. Zaznacz „Model językowy niedostępny”: komunikat „Asystent jest chwilowo niedostępny”, historia zachowana.
3. Zaznacz „Rozpoznawanie mowy niedostępne” i nagraj wiadomość: propozycja wpisania wiadomości, rozmowa trwa.
4. Zaznacz „Synteza mowy niedostępna” i kliknij „Odsłuchaj”: odpowiedź zostaje jako tekst.

Z backendem błędy pokazuje się naprawdę: wyłączenie Ollama (`ollama stop` albo zamknięcie aplikacji) daje wariant 4 z ponowieniami po stronie serwera.
