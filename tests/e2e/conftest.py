"""Wspólne przygotowanie testów E2E interfejsu (Playwright + Chromium).

Interfejs jest serwowany z katalogu frontend/ przez lokalny serwer HTTP (mikrofon działa tylko
na stronach z localhost). Chromium dostaje wirtualny mikrofon odtwarzający wygenerowany plik WAV,
więc nagrywanie da się sprawdzić bez prawdziwego mikrofonu.

Uruchomienie z katalogu głównego repozytorium:
    pytest tests/e2e
Z prawdziwym backendem (dodatkowo testy oznaczone jako backend):
    E2E_BASE_URL=http://localhost:8000 pytest tests/e2e
Własna przeglądarka zamiast pobranej przez Playwright: zmienna CHROMIUM_PATH.
"""
from __future__ import annotations

import functools
import http.server
import math
import os
import struct
import threading
import wave
from pathlib import Path

import pytest
from playwright.sync_api import Page, sync_playwright

ROOT = Path(__file__).resolve().parents[2]
FRONTEND = ROOT / "frontend"
BACKEND = ROOT / "backend"


def write_speechlike_wav(path: Path, seconds: float = 4.0, rate: int = 48_000) -> Path:
    """Ton 220 Hz z modulacją amplitudy: dla wskaźnika poziomu i walidacji wygląda jak mowa."""
    frames = bytearray()
    for i in range(int(seconds * rate)):
        t = i / rate
        envelope = 0.5 + 0.5 * math.sin(2 * math.pi * 3 * t)
        sample = 0.3 * envelope * math.sin(2 * math.pi * 220 * t)
        frames += struct.pack("<h", int(sample * 32767))
    with wave.open(str(path), "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(rate)
        wav.writeframes(bytes(frames))
    return path


class _QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


@pytest.fixture(scope="session")
def frontend_url():
    handler = functools.partial(_QuietHandler, directory=str(FRONTEND))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield f"http://localhost:{server.server_port}"
    server.shutdown()


@pytest.fixture(scope="session")
def backend_url():
    url = os.environ.get("E2E_BASE_URL")
    if not url:
        pytest.skip("brak E2E_BASE_URL: test wymaga uruchomionego backendu")
    return url.rstrip("/")


@pytest.fixture(scope="session")
def fake_audio(tmp_path_factory) -> Path:
    return write_speechlike_wav(tmp_path_factory.mktemp("audio") / "mikrofon.wav")


@pytest.fixture(scope="session")
def browser(fake_audio):
    args = [
        "--use-fake-ui-for-media-stream",
        "--use-fake-device-for-media-stream",
        f"--use-file-for-fake-audio-capture={fake_audio}",
        "--autoplay-policy=no-user-gesture-required",
        "--disable-background-networking",
        "--disable-component-update",
    ]
    if hasattr(os, "geteuid") and os.geteuid() == 0:
        args.append("--no-sandbox")
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH") or None, args=args)
        yield browser
        browser.close()


@pytest.fixture
def page(browser) -> Page:
    context = browser.new_context(viewport={"width": 1280, "height": 860}, locale="pl-PL")
    page = context.new_page()
    page.set_default_timeout(10_000)
    errors: list[str] = []
    page.on("pageerror", lambda err: errors.append(str(err)))
    # czcionki z Google Fonts nie są potrzebne do testów i nie zawsze są osiągalne
    page.route("https://fonts.googleapis.com/**", lambda r: r.fulfill(status=200, body="", content_type="text/css"))
    page.route("https://fonts.gstatic.com/**", lambda r: r.abort())
    yield page
    context.close()
    assert not errors, f"błędy JavaScript na stronie: {errors}"


# ---------------------------------------------------------------- pomocnicze kroki


def wait_for_answer(page: Page) -> None:
    page.wait_for_selector(".msg--typing", state="detached")


def send(page: Page, text: str) -> None:
    page.fill("#composer-input", text)
    page.press("#composer-input", "Enter")
    wait_for_answer(page)


def last_assistant_text(page: Page) -> str:
    return page.locator(".msg--assistant .msg__text").last.inner_text()


def record(page: Page, seconds: float = 1.2) -> None:
    """Nagrywa przez wirtualny mikrofon i czeka na koniec rozpoznawania."""
    page.click("#mic-btn")
    page.wait_for_selector('#recbar[data-mode="recording"]')
    page.wait_for_timeout(int(seconds * 1000))
    page.click("#mic-btn")
    page.wait_for_selector("#recbar", state="hidden")
