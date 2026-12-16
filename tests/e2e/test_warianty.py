"""Testy funkcjonalne czterech wariantów schematu interakcji (L10-B1).

Domyślnie działają na symulacji w przeglądarce (bez backendu), więc można je uruchomić zawsze.
Testy oznaczone `backend` przechodzą te same ścieżki na prawdziwym backendzie (E2E_BASE_URL).
"""
import re

import pytest

from conftest import last_assistant_text, record, send, wait_for_answer


def open_demo(page, frontend_url, extra=""):
    page.goto(f"{frontend_url}/index.html?mode=mock{extra}")
    page.wait_for_selector(".msg--assistant")


def receipt_value(page, label):
    line = page.locator(".receipt .line, .receipt .receipt__total").filter(has_text=label).first
    return line.locator("dd").inner_text().replace("\xa0", " ")


# ---------------------------------------------------------------- wariant 1: przebieg prawidłowy

def test_variant_1_text(page, frontend_url):
    open_demo(page, frontend_url)
    send(page, "Chcę słuchawki do 200 zł")
    assert "douszne czy nauszne" in last_assistant_text(page)
    assert receipt_value(page, "Budżet") == "do 200,00 zł"
    assert page.locator(".line--asking").count() == 2

    send(page, "Nauszne, bezprzewodowe, czarne")
    names = page.locator(".product__name").all_inner_texts()
    assert names == ["Nordtone H3", "Nordtone H1", "Echo Arc 200"]
    assert receipt_value(page, "Kolor") == "czarny"

    page.locator(".product__choose").first.click()
    wait_for_answer(page)
    assert page.inner_text(".selection__name").strip() == "Nordtone H3"
    assert "Nordtone H3" in page.inner_text(".receipt__stamp")

    page.get_by_role("button", name="Zakończ", exact=True).click()
    page.wait_for_selector("#ended-bar")
    assert "Twój wybór: Nordtone H3" in last_assistant_text(page)


def test_variant_1_voice_with_reading_aloud(page, frontend_url):
    open_demo(page, frontend_url)
    page.check("#tts-auto", force=True)
    record(page)
    assert page.input_value("#composer-input") == "Chcę słuchawki do 200 zł."
    assert "Sprawdź rozpoznany tekst" in page.inner_text("#composer-hint")
    page.click("#send-btn")
    wait_for_answer(page)
    # odpowiedź jest od razu wysyłana do syntezy (w symulacji: syntezator przeglądarki)
    page.wait_for_function("document.querySelectorAll('.speak[data-state=\"loading\"], .speak[data-state=\"playing\"], .speak[data-state=\"error\"], .speak[data-state=\"idle\"]').length > 0")
    record(page)
    assert page.input_value("#composer-input") == "Nauszne, bezprzewodowe, czarne."
    page.click("#send-btn")
    wait_for_answer(page)
    assert page.locator(".product").count() == 3


def test_variant_1_new_search_after_selection(page, frontend_url):
    open_demo(page, frontend_url)
    send(page, "Laptop do nauki do 3000 zł")
    page.locator(".product__choose").first.click()
    wait_for_answer(page)
    page.click("text=Nowe wyszukiwanie")
    assert page.is_visible(".divider")
    assert page.inner_text(".receipt__empty").startswith("Tu pojawi się")


# ---------------------------------------------------------------- wariant 2: świadome zakończenie

def test_variant_2_end_button_with_confirmation(page, frontend_url):
    open_demo(page, frontend_url)
    send(page, "Szukam laptopa do nauki")
    page.click("#end-btn")
    assert page.is_visible("#end-dialog")
    page.click("#end-dialog >> text=Wróć do rozmowy")
    assert not page.is_visible("#ended-bar")
    page.click("#end-btn")
    page.click("#end-dialog-confirm")
    page.wait_for_selector("#ended-bar")
    assert "Zebrane wymagania: laptopy" in last_assistant_text(page)
    page.click("#ended-new-btn")
    assert page.is_visible("#composer")


def test_variant_2_end_by_message(page, frontend_url):
    open_demo(page, frontend_url)
    send(page, "Szukam laptopa do nauki")
    send(page, "Jednak rezygnuję")
    assert page.inner_text("#status .status__text") == "Rozmowa zakończona"
    assert "kończę wyszukiwanie" in last_assistant_text(page)


def test_variant_2_session_expires(page, frontend_url):
    open_demo(page, frontend_url, "&debug=1")
    send(page, "Szukam laptopa do nauki")
    page.click("#debug-expire")
    send(page, "Do 3000 zł")
    assert page.inner_text(".msg--error .msg__title") == "Sesja wygasła"
    assert page.is_visible("#ended-bar")


# ---------------------------------------------------------------- wariant 3: błędne dane

def test_variant_3_empty_and_too_long_message(page, frontend_url):
    open_demo(page, frontend_url)
    page.fill("#composer-input", "   ")
    page.press("#composer-input", "Enter")
    assert "Napisz, czego szukasz" in page.inner_text("#composer-hint")
    page.fill("#composer-input", "x" * 501)
    assert page.is_disabled("#send-btn")
    assert "za długa" in page.inner_text("#composer-hint")


def test_variant_3_three_failed_attempts_end_search(page, frontend_url):
    open_demo(page, frontend_url)
    send(page, "Jaka jutro będzie pogoda?")
    assert page.locator(".msg--hint").count() == 1
    send(page, "abc")
    send(page, "xyz")
    assert page.inner_text("#status .status__text") == "Wyszukiwanie przerwane"
    assert page.is_visible("#ended-bar")


def test_variant_3_unrealistic_budget_and_dont_know(page, frontend_url):
    open_demo(page, frontend_url)
    send(page, "Słuchawki douszne przewodowe do 20 zł")
    assert page.locator(".msg--warn").count() == 1
    assert "49 zł" in last_assistant_text(page)
    page.click(".chip >> text=Tak, do 49 zł")
    wait_for_answer(page)
    assert page.locator(".product__name").all_inner_texts() == ["Brzmik In 5"]

    send(page, "Szukam laptopa")
    send(page, "nie wiem")
    assert receipt_value(page, "Przeznaczenie") == "dowolne"


def test_variant_3_no_speech_in_recording(page, frontend_url):
    open_demo(page, frontend_url, "&debug=1")
    page.check("[data-debug=noSpeech]")
    record(page)
    assert "Nie usłyszałem mowy" in page.inner_text("#composer-hint")
    assert page.input_value("#composer-input") == ""


def test_variant_3_too_short_and_cancelled_recording(page, frontend_url):
    open_demo(page, frontend_url)
    page.click("#mic-btn")
    page.wait_for_selector('#recbar[data-mode="recording"]')
    page.click("#mic-btn")
    page.wait_for_function("document.querySelector('#composer-hint').textContent.includes('za krótkie')")
    page.click("#mic-btn")
    page.wait_for_selector('#recbar[data-mode="recording"]')
    page.wait_for_timeout(700)
    page.keyboard.press("Escape")
    page.wait_for_selector("#recbar", state="hidden")
    assert page.inner_text("#composer-hint") == "Nagrywanie anulowane."


def test_variant_3_question_outside_knowledge_base(page, frontend_url):
    open_demo(page, frontend_url)
    send(page, "Ile kosztuje wymiana ekranu w laptopie?")
    assert last_assistant_text(page).startswith("Nie mam tej informacji w bazie wiedzy")
    assert page.locator(".sources").count() == 0
    send(page, "Ile mam dni na zwrot?")
    assert "30 dni" in last_assistant_text(page)
    assert "Zwroty" in page.locator(".sources").last.inner_text()


# ---------------------------------------------------------------- wariant 4: błąd systemu

def test_variant_4_no_connection_then_retry(page, frontend_url):
    open_demo(page, frontend_url, "&debug=1")
    page.check("[data-debug=failNetwork]")
    send(page, "Chcę słuchawki do 200 zł")
    assert page.inner_text(".msg--error .msg__title") == "Brak połączenia z serwerem"
    assert page.inner_text("#status .status__text") == "Brak połączenia z serwerem"
    page.uncheck("[data-debug=failNetwork]")
    page.get_by_role("button", name="Spróbuj ponownie").click()
    wait_for_answer(page)
    assert "douszne czy nauszne" in last_assistant_text(page)


def test_variant_4_model_unavailable_then_give_up(page, frontend_url):
    open_demo(page, frontend_url, "&debug=1")
    page.check("[data-debug=failLlm]")
    send(page, "Chcę słuchawki do 200 zł")
    assert page.inner_text(".msg--error .msg__title") == "Asystent jest chwilowo niedostępny"
    page.locator(".msg--error").get_by_role("button", name="Zakończ rozmowę").click()
    page.click("#end-dialog-confirm")
    page.wait_for_selector("#ended-bar")


def test_variant_4_speech_services_unavailable_conversation_continues(page, frontend_url):
    open_demo(page, frontend_url, "&debug=1")
    page.check("[data-debug=failStt]")
    record(page)
    assert "Rozpoznawanie mowy jest chwilowo niedostępne" in page.inner_text("#composer-hint")
    page.check("[data-debug=failTts]")
    page.locator(".speak").first.click()
    page.wait_for_selector('.speak[data-state="error"]')
    send(page, "Chcę słuchawki do 200 zł")
    assert "douszne czy nauszne" in last_assistant_text(page)


# ---------------------------------------------------------------- widok na telefonie

def test_mobile_layout(browser, frontend_url):
    context = browser.new_context(viewport={"width": 390, "height": 844})
    page = context.new_page()
    page.route("https://fonts.googleapis.com/**", lambda r: r.fulfill(status=200, body="", content_type="text/css"))
    page.goto(f"{frontend_url}/index.html")
    send(page, "Buty do biegania, rozmiar 42")
    send(page, "do 400 zł")
    assert "Buty sportowe, do 400 zł" in page.inner_text("#receipt-summary").replace("\xa0", " ")
    assert not page.is_visible("#receipt")
    page.click("#receipt-toggle")
    assert page.is_visible("#receipt")
    width = page.evaluate("document.documentElement.scrollWidth")
    assert width <= 390, "strona nie przewija się w poziomie"
    context.close()


# ---------------------------------------------------------------- prawdziwy backend

@pytest.mark.backend
def test_backend_full_flow(page, backend_url):
    page.goto(f"{backend_url}/?mode=api")
    page.wait_for_selector(".msg--assistant")
    page.wait_for_function("document.querySelector('#status').dataset.state === 'ready'", timeout=15_000)
    send(page, "Chcę nauszne bezprzewodowe słuchawki do 200 zł")
    page.wait_for_selector(".product, .msg--assistant:last-child .msg__text", timeout=120_000)
    if page.locator(".product").count() == 0:
        send(page, "Nauszne, bezprzewodowe")
    assert page.locator(".product").count() >= 1
    assert page.locator(".msg--error").count() == 0
    price = page.locator(".product__price").first.inner_text()
    assert int(re.sub(r"\D", "", price)) <= 200


@pytest.mark.backend
def test_backend_knowledge_question(page, backend_url):
    page.goto(f"{backend_url}/?mode=api")
    page.wait_for_selector(".msg--assistant")
    send(page, "Ile mam dni na zwrot towaru?")
    assert "30" in last_assistant_text(page)
    assert "Zwroty" in page.locator(".sources").last.inner_text()


@pytest.mark.backend
def test_backend_voice_and_speech(page, backend_url):
    page.goto(f"{backend_url}/?mode=api")
    page.wait_for_selector(".msg--assistant")
    record(page, seconds=1.5)
    hint = page.inner_text("#composer-hint")
    # wirtualny mikrofon odtwarza ton, nie mowę: poprawne są oba wyniki, ważne, że nie ma błędu usługi
    assert page.input_value("#composer-input") or "Nie usłyszałem mowy" in hint
    assert "niedostępne" not in hint
    page.locator(".speak").first.click()
    page.wait_for_selector('.speak[data-state="playing"]', timeout=30_000)
