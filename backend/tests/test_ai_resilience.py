"""Gemini reliability: retry on 429, fallback model, cooldown, no crash. Uses a fake Gemini server (no network)."""
import json

import fakeredis
import httpx
import pytest
from fastapi import HTTPException

from app.core import redis as rds
from app.core.config import get_settings
from app.services import ai_gemini

GOOD = {"doc_type": "bill", "title": {"ur": "ب", "ro": "b", "en": "Bill"}, "lines": [], "summary": [],
        "todo": {"label": {"ur": "", "ro": "", "en": ""}, "text": {"ur": "", "ro": "", "en": ""}}, "terms": [], "caution": None}


def reply(payload):
    return httpx.Response(200, json={"candidates": [{"content": {"parts": [{"text": json.dumps(payload)}]}}]})


@pytest.fixture(autouse=True)
def setup(monkeypatch):
    rds.set_redis(fakeredis.aioredis.FakeRedis(decode_responses=True))
    s = get_settings()
    monkeypatch.setattr(s, "gemini_api_key", "k")
    monkeypatch.setattr(ai_gemini, "_gate", None)

    async def no_sleep(_): pass
    monkeypatch.setattr(ai_gemini.asyncio, "sleep", no_sleep)    # keep tests fast
    yield
    ai_gemini._client = None


def fake(monkeypatch, handler):
    ai_gemini._client = httpx.AsyncClient(transport=httpx.MockTransport(handler))


async def test_retries_then_succeeds(monkeypatch):
    calls = []
    def h(req):
        calls.append(1)
        return httpx.Response(429) if len(calls) < 3 else reply(GOOD)
    fake(monkeypatch, h)
    res, demo = await ai_gemini.explain_image(b"x")
    assert res.doc_type == "bill" and not demo and len(calls) == 3


async def test_falls_back_to_second_model(monkeypatch):
    seen = []
    def h(req):
        seen.append(req.url.path)
        return httpx.Response(429) if "3.5-flash:" in req.url.path else reply(GOOD)
    fake(monkeypatch, h)
    res, _ = await ai_gemini.explain_image(b"x")
    assert res.doc_type == "bill" and any("flash-lite" in p for p in seen)


async def test_all_models_busy_returns_503_with_retry_after(monkeypatch):
    fake(monkeypatch, lambda req: httpx.Response(429))
    with pytest.raises(HTTPException) as e:
        await ai_gemini.explain_image(b"x")
    assert e.value.status_code == 503 and e.value.headers["Retry-After"] == "30"
    # cooldown is now set: next call fails fast, without touching the network
    calls = []
    fake(monkeypatch, lambda req: calls.append(1) or reply(GOOD))
    with pytest.raises(HTTPException):
        await ai_gemini.explain_image(b"x")
    assert calls == []


async def test_bad_key_does_not_retry(monkeypatch):
    calls = []
    fake(monkeypatch, lambda req: calls.append(1) or httpx.Response(403))
    with pytest.raises(HTTPException) as e:
        await ai_gemini.explain_image(b"x")
    assert e.value.status_code == 502 and len(calls) == 1


async def test_garbage_output_never_returned(monkeypatch):
    fake(monkeypatch, lambda req: reply({"nonsense": 1}))
    with pytest.raises(HTTPException):
        await ai_gemini.explain_image(b"x")


async def test_busy_main_model_moves_on_without_retrying(monkeypatch):
    seen = []
    def h(req):
        seen.append(req.url.path)
        return httpx.Response(503) if "3.5-flash:" in req.url.path else reply(GOOD)
    fake(monkeypatch, h)
    await ai_gemini.explain_image(b"x")
    assert sum("3.5-flash:" in p for p in seen) == 1      # one try on the busy model, then straight to the fallback


async def test_translate_fills_translation_slots_and_keeps_original(monkeypatch):
    doc = {**GOOD, "summary": [{"ur": "u", "ro": "r", "en": "Pay by 10 Jan"}],
           "lines": [{"t": "kv", "en": "Total", "ven": "Rs 500"}]}
    def h(req):
        items = json.loads(json.loads(req.content)["contents"][0]["parts"][0]["text"].split("\n\n", 1)[1])
        return reply(["ES:" + x for x in items])
    fake(monkeypatch, h)
    out = await ai_gemini.translate(ai_gemini.ExplainResult.model_validate(doc), "es")
    assert out.summary[0].ur == "ES:Pay by 10 Jan" and out.summary[0].en == "Pay by 10 Jan"
    assert out.lines[0].ur == "ES:Total" and out.lines[0].vur == "ES:Rs 500" and out.lines[0].en == "Total"


async def test_own_key_is_used_and_a_bad_one_is_reported(monkeypatch):
    keys = []
    def h(req):
        keys.append(req.headers["x-goog-api-key"])
        return httpx.Response(403) if req.headers["x-goog-api-key"] == "bad" else reply(GOOD)
    fake(monkeypatch, h)
    await ai_gemini.explain_image(b"x", own_key="mine")
    assert keys == ["mine"]
    with pytest.raises(HTTPException) as e:
        await ai_gemini.explain_image(b"x", own_key="bad")
    assert e.value.status_code == 400 and e.value.detail == "own_key_invalid"
