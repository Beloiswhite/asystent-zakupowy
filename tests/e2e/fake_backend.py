"""Backend na potrzeby testów interfejsu, zgodny z kontraktem API z README.

Przechwytuje zapytania strony (page.route) i odpowiada tak jak przyszły backend FastAPI.
Produkty pochodzą z prawdziwego katalogu i rekomendera (backend/app), więc test sprawdza
także współpracę interfejsu z modułami osoby B. Logika rozmowy jest uproszczona do scenariusza
z wariantu 1 (słuchawki).
"""
from __future__ import annotations

import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))

from app.catalog import load_catalog, missing_requirements  # noqa: E402
from app.recommender import public_product, recommend  # noqa: E402

STT_TEXT = "Chcę słuchawki do 200 zł."
WAV = (Path(__file__).parent / "assets" / "odpowiedz.wav")


@dataclass
class FakeBackend:
    fail_chat: bool = False          # 503 llm_unavailable
    expire: bool = False             # 404 session_expired
    stt_error: str | None = None     # np. "no_speech", "stt_unavailable"
    tts_error: str | None = None
    requests: list[dict] = field(default_factory=list)
    sessions: dict = field(default_factory=dict)

    def install(self, page) -> "FakeBackend":
        page.route("**/health", self._health)
        page.route("**/api/**", self._api)
        page.route("**/audio/**", self._audio)
        return self

    # ------------------------------------------------------------ pomocnicze

    def calls(self, path: str) -> list[dict]:
        return [r for r in self.requests if r["path"] == path]

    @staticmethod
    def _json(route, status, body):
        route.fulfill(status=status, content_type="application/json", body=json.dumps(body, ensure_ascii=False))

    def _health(self, route):
        self._json(route, 200, {"stt": "ready", "tts": "ready", "llm": "ready", "rag": "ready"})

    def _audio(self, route):
        route.fulfill(status=200, content_type="audio/wav", body=WAV.read_bytes())

    # ------------------------------------------------------------ API

    def _api(self, route):
        request = route.request
        path = re.sub(r"^https?://[^/]+", "", request.url)
        record = {"path": path, "method": request.method, "headers": dict(request.headers)}
        if path.endswith("/api/stt"):
            body = request.post_data_buffer or b""
            record["size"] = len(body)
            record["has_audio_field"] = b'name="audio"' in body
            self.requests.append(record)
            if self.stt_error:
                status = 503 if self.stt_error.endswith("unavailable") else 422
                return self._json(route, status, {"error": self.stt_error, "detail": "test"})
            return self._json(route, 200, {"text": STT_TEXT, "language": "pl", "confidence": 0.94,
                                           "duration_s": 1.2, "processing_ms": 640})
        if path.endswith("/api/tts"):
            record["json"] = json.loads(request.post_data or "{}")
            self.requests.append(record)
            if self.tts_error:
                return self._json(route, 503, {"error": self.tts_error, "detail": "test"})
            return self._json(route, 200, {"audio_url": "/audio/odpowiedz.wav", "duration_s": 1.0, "cached": False})
        if "/api/session/" in path and request.method == "DELETE":
            self.requests.append(record)
            return route.fulfill(status=204, body="")
        if path.endswith("/api/chat"):
            record["json"] = json.loads(request.post_data or "{}")
            self.requests.append(record)
            if self.fail_chat:
                return self._json(route, 503, {"error": "llm_unavailable", "detail": "test"})
            if self.expire:
                return self._json(route, 404, {"error": "session_expired", "detail": "test"})
            return self._json(route, 200, self._chat(record["json"]))
        return self._json(route, 404, {"error": "not_found", "detail": path})

    def _chat(self, body: dict) -> dict:
        catalog = load_catalog()
        sid = body["session_id"]
        req = self.sessions.setdefault(sid, {"category": None, "budget_max": None, "attributes": {}})
        if body.get("selected_product_id"):
            product = catalog.get(body["selected_product_id"])
            chosen = public_product(product, catalog.category(product.category), req["budget_max"], req["attributes"])
            return self._response(req, "selected", f"Dobry wybór. {chosen['name']} spełnia Twoje wymagania.",
                                  selected_product=chosen)

        text = body.get("message", "").lower()
        if "słuchawk" in text:
            req.update(category="sluchawki", attributes={"typ": None, "lacznosc": None, "redukcja_szumow": None, "kolor": None})
            budget = re.search(r"(\d+)\s*zł", text)
            req["budget_max"] = int(budget.group(1)) if budget else None
        if req["category"] == "sluchawki":
            if "nauszne" in text:
                req["attributes"]["typ"] = "nauszne"
            if "bezprzewodow" in text:
                req["attributes"]["lacznosc"] = "bezprzewodowe"
        if not req["category"]:
            return self._response(req, "out_of_scope", "Pomagam w wyborze słuchawek, butów sportowych i laptopów.",
                                  suggestions=["Słuchawki do 200 zł"])

        missing = missing_requirements(req, catalog)
        if missing:
            cat = catalog.category(req["category"])
            question = " ".join(cat.question(m) for m in missing[:2])
            return self._response(req, "asking", f"Jasne, szukamy: {cat.label}. {question}",
                                  missing=missing, asking_about=missing[:2],
                                  suggestions=["Nauszne, bezprzewodowe", "Nie wiem"])
        result = recommend(req, catalog)
        names = ", ".join(p["name"] for p in result.products)
        return self._response(req, "recommending", f"Mam {len(result.products)} propozycje: {names}.",
                              products=result.products, suggestions=["Coś tańszego"])

    @staticmethod
    def _response(req, state, reply, **extra) -> dict:
        body = {"reply": reply, "state": state, "requirements": req, "products": [], "sources": [],
                "missing": [], "asking_about": [], "suggestions": [], "timings": {"llm": 850, "total": 910}}
        body.update(extra)
        return body
