"""Interfejs w trybie API (wszystkie moduły przez backend) z backendem zgodnym z kontraktem (L8-B3).

Sprawdza pełny przepływ głos → /api/stt → /api/chat → /api/tts, obsługę błędów backendu
oraz to, że interfejs pokazuje dane zwracane przez prawdziwy katalog i rekomender.
"""
import pytest

from conftest import last_assistant_text, record, send, wait_for_answer
from fake_backend import STT_TEXT, FakeBackend, load_catalog, recommend


@pytest.fixture
def backend(page):
    return FakeBackend().install(page)


def open_app(page, frontend_url, extra=""):
    page.goto(f"{frontend_url}/index.html?mode=api{extra}")
    page.wait_for_selector(".msg--assistant")


def test_voice_question_recommendation_selection_and_speech(page, frontend_url, backend):
    open_app(page, frontend_url, "&debug=1")
    assert page.inner_text("#status .status__text") == "Gotowy"

    # głos -> /api/stt -> tekst w polu do sprawdzenia
    record(page)
    assert page.input_value("#composer-input") == STT_TEXT
    stt = backend.calls("/api/stt")[0]
    assert stt["has_audio_field"] and stt["size"] > 1000
    assert "640 ms" in page.inner_text("#debug-timings")

    # tekst -> /api/chat: dopytanie o brakujące parametry
    page.click("#send-btn")
    wait_for_answer(page)
    assert "Wolisz słuchawki douszne czy nauszne?" in last_assistant_text(page)
    assert page.locator(".line--asking").count() == 2
    assert "llm: 850 ms" in page.inner_text("#debug-timings")

    # podpowiedź z backendu -> rekomendacje z prawdziwego rekomendera
    page.click(".chip >> text=Nauszne, bezprzewodowe")
    wait_for_answer(page)
    expected = [p["name"] for p in recommend(backend.sessions[backend.calls("/api/chat")[0]["json"]["session_id"]],
                                             load_catalog()).products]
    assert page.locator(".product__name").all_inner_texts() == expected
    page.locator(".product__more summary").first.click()
    assert "Bateria" in page.locator(".product__more p").first.inner_text()

    # wybór produktu
    page.locator(".product__choose").first.click()
    wait_for_answer(page)
    assert page.inner_text(".selection__name").strip() == expected[0]
    assert backend.calls("/api/chat")[-1]["json"]["selected_product_id"] == "s1"

    # odsłuchanie odpowiedzi przez /api/tts z wybranym głosem i tempem
    page.select_option("#tts-voice", "pl_PL-darkman-medium")
    page.click(".segmented__option >> text=Wolniej")
    page.locator(".speak").nth(-2).click()
    page.wait_for_selector('.speak[data-state="playing"]')
    tts = backend.calls("/api/tts")[-1]["json"]
    assert tts["voice"] == "pl_PL-darkman-medium" and tts["speed"] == 0.85
    assert tts["text"].startswith("Dobry wybór.")


def test_model_unavailable_then_retry(page, frontend_url, backend):
    open_app(page, frontend_url)
    backend.fail_chat = True
    send(page, "Chcę słuchawki do 200 zł")
    assert page.inner_text(".msg--error .msg__title") == "Asystent jest chwilowo niedostępny"
    assert page.inner_text("#status .status__text") == "Asystent niedostępny"
    assert page.locator(".msg__flag").inner_text() == "Nie wysłano"

    backend.fail_chat = False
    page.get_by_role("button", name="Spróbuj ponownie").click()
    wait_for_answer(page)
    assert page.locator(".msg--error").count() == 0
    assert page.locator(".msg__flag").count() == 0
    assert page.inner_text("#status .status__text") == "Gotowy"
    assert len(backend.calls("/api/chat")) == 2


def test_session_expired(page, frontend_url, backend):
    open_app(page, frontend_url)
    backend.expire = True
    send(page, "Chcę słuchawki do 200 zł")
    assert page.inner_text(".msg--error .msg__title") == "Sesja wygasła"
    assert page.is_visible("#ended-bar")


@pytest.mark.parametrize("code,fragment", [
    ("no_speech", "Nie usłyszałem mowy"),
    ("audio_too_long", "za długie"),
    ("stt_unavailable", "Rozpoznawanie mowy jest chwilowo niedostępne"),
])
def test_speech_recognition_errors(page, frontend_url, backend, code, fragment):
    open_app(page, frontend_url)
    backend.stt_error = code
    record(page)
    assert fragment in page.inner_text("#composer-hint")
    assert page.input_value("#composer-input") == ""
    assert not page.is_disabled("#mic-btn")


def test_speech_synthesis_error_keeps_conversation(page, frontend_url, backend):
    open_app(page, frontend_url)
    backend.tts_error = "tts_unavailable"
    page.locator(".speak").first.click()
    page.wait_for_selector('.speak[data-state="error"]')
    assert "Synteza mowy jest chwilowo niedostępna" in page.inner_text("#composer-hint")
    send(page, "Chcę słuchawki do 200 zł")
    assert "Wolisz" in last_assistant_text(page)


def test_backend_down_shows_offline_status(page, frontend_url):
    page.route("**/health", lambda r: r.abort())
    page.route("**/api/**", lambda r: r.abort())
    open_app(page, frontend_url)
    page.wait_for_function("document.querySelector('#status').dataset.state === 'offline'")
    send(page, "Chcę słuchawki do 200 zł")
    assert page.inner_text(".msg--error .msg__title") == "Brak połączenia z serwerem"
