"""Gemini wrapper: image in -> trilingual ExplainResult out. Uses the FREE tier (AI Studio key).

Demo mode: if GEMINI_API_KEY is empty we return a bundled sample, so the whole app works offline.
"""
import asyncio
import base64
import json
import random
from pathlib import Path

import httpx
from fastapi import HTTPException
from pydantic import ValidationError

from ..core.config import get_settings
from ..core.redis import get_redis
from ..views.document import ExplainResult

SAMPLES = Path(__file__).resolve().parent.parent / "samples"

PROMPT = """You are an assistant that explains a photographed paper (bill, bank letter, lab report,
notice, school textbook page...) to ordinary Pakistani readers who struggle with English.

The paper may be printed in ANY language (English, Arabic, French, Urdu, ...). First detect that language.
Return ONLY JSON in exactly this shape (all explanation text in THREE languages):
{
 "doc_type": "bill|lab|book|other",
 "src": "ISO 639-1 code of the language printed on the paper, e.g. en, ar, fr, ur",
 "title": {"ur":"..","ro":"..","en":".."},
 "lines": [ ...printed lines IN THE SAME ORDER as on the paper... ],
 "summary": [ {"ur":"..","ro":"..","en":".."}, ... 3 to 5 short plain sentences ],
 "todo": {"label":{ur,ro,en}, "text":{ur,ro,en}},
 "terms": [ {"term":{ur,ro,en}, "meaning":{ur,ro,en}}, ... up to 4 hard words ],
 "caution": {ur,ro,en} or null
}
Line objects:
 {"t":"head","en":original,"ur":urdu,"ro":roman}                       title/header lines
 {"t":"kv","en":label,"ur":..,"ro":..,"ven":value,"vur":..,"vro":..}   label + value pairs ("total" instead of "kv" for the grand total)
 {"t":"para","en":original,"ur":..,"ro":..}                             paragraphs
 {"t":"eq","en":formula,"ur":formula,"ro":formula}                      formulas
 {"t":"th","cols":[{"en","ur","ro"},..]} and {"t":"row","cols":[..],"flag":true|false}   tables
NON-ENGLISH PAPERS (src is not "en"): put the text EXACTLY as printed, in its own script, in "o"
 (and "vo" for a value, and "o" inside every table cell). Then "en" holds the ENGLISH TRANSLATION, and "ur"/"ro" the
 Urdu/Roman translation. For an English paper leave "o"/"vo" out: "en" is the printed text.
RULES:
- Urdu: simple, clear, standard words. Short sentences. Urdu script, RTL.
- "ro" is Roman Urdu (Urdu written in English letters), easy to read aloud.
- NEVER change numbers, dates, names, units. Copy them exactly.
- Medical reports: show only the reference ranges and flags printed on the paper.
  Do NOT say a result is good/bad/normal/abnormal yourself. Put the sentence
  "ask your doctor" in todo, and set caution.
- If the image is not a readable paper, return doc_type "other" with one head line saying so.
"""


SAMPLE_KINDS = ("bill", "lab", "book", "ar", "fr")   # ar / fr = papers printed in Arabic / French


def demo_result(hint: str) -> dict:
    name = hint if hint in SAMPLE_KINDS else "bill"
    return json.loads((SAMPLES / f"{name}.json").read_text(encoding="utf-8"))


# ---------------------------------------------------------------------------------------------
# Reliability layer. The FREE Gemini tier has small per-minute limits, so one busy minute must not
# break the app. We combine: shared connection pool, concurrency cap, retries with backoff, a model
# fallback chain, a Redis "cooldown" circuit breaker, and a per-image lock (no duplicate calls).
# ---------------------------------------------------------------------------------------------
_client: httpx.AsyncClient | None = None
_gate: asyncio.Semaphore | None = None
RETRY_STATUS = {429, 500, 502, 503, 504}


def _http() -> httpx.AsyncClient:
    """One shared client = connections are reused (no new TLS handshake per request = faster)."""
    global _client
    if _client is None:
        _client = httpx.AsyncClient(timeout=httpx.Timeout(45, connect=8),
                                    limits=httpx.Limits(max_connections=20, max_keepalive_connections=10))
    return _client


def _limit() -> asyncio.Semaphore:
    """At most N calls to Gemini at the same time, the rest wait in line instead of getting 429."""
    global _gate
    if _gate is None:
        _gate = asyncio.Semaphore(get_settings().gemini_concurrency)
    return _gate


def _thinking(model: str) -> dict:
    """Reading a photo needs no long "thinking": switching it off makes answers much faster.
    Flash takes thinkingBudget=0; Flash-Lite rejects that and wants thinkingLevel instead."""
    return {"thinkingLevel": "minimal"} if "lite" in model else {"thinkingBudget": 0}


def _body(jpeg: bytes, model: str) -> dict:
    return {
        "contents": [{"parts": [
            {"text": PROMPT},
            {"inline_data": {"mime_type": "image/jpeg", "data": base64.b64encode(jpeg).decode()}},
        ]}],
        "generationConfig": {
            "responseMimeType": "application/json",   # JSON mode: parseable output, no markdown fences
            "temperature": 0.2,
            "maxOutputTokens": 8192,
            "thinkingConfig": _thinking(model),
        },
    }


def _retry_after(r: httpx.Response, attempt: int) -> float:
    """Honour the server's Retry-After if present, else exponential backoff with jitter."""
    try:
        return min(float(r.headers["retry-after"]), 20)
    except (KeyError, ValueError):
        return min(2 ** attempt, 8) + random.random()


async def _call_model(model: str, body: dict, key: str, retries: int, parse=ExplainResult.model_validate,
                      fast_fail: bool = False):
    """One model, a few tries. Raises _Busy when the model is rate-limited / down.
    fast_fail: another model is waiting in the chain, so on "busy" move on at once instead of sleeping."""
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    last = "ai_unreachable"
    for attempt in range(retries + 1):
        try:
            async with _limit():
                # key goes in a header, not the URL, so it never lands in access logs
                r = await _http().post(url, json=body, headers={"x-goog-api-key": key})
        except httpx.HTTPError:
            last = "ai_unreachable"
        else:
            if r.status_code == 200:
                try:
                    text = r.json()["candidates"][0]["content"]["parts"][0]["text"]
                    return parse(json.loads(text))
                except (KeyError, IndexError, ValueError, ValidationError):
                    last = "ai_bad_output"          # off-schema / blocked: worth one more try, never stored
            elif r.status_code in RETRY_STATUS:
                last = "ai_busy" if r.status_code in (429, 503) else "ai_error"
                if fast_fail and r.status_code in (429, 503):
                    break
                if attempt < retries:
                    await asyncio.sleep(_retry_after(r, attempt))
                continue
            else:
                raise HTTPException(502, "ai_error")   # 400/401/403: retrying will not help (bad key etc.)
        if attempt < retries:
            await asyncio.sleep(min(2 ** attempt, 4) + random.random())
    raise _Busy(last)


class _Busy(Exception):
    def __init__(self, code: str):
        self.code = code


def _models() -> list[str]:
    s = get_settings()
    return [m.strip() for m in [s.gemini_model, *s.gemini_fallback_models.split(",")] if m.strip()]


async def _ask(make_body, parse=ExplainResult.model_validate, own_key: str | None = None):
    """Walk the model chain: main model first, the fallbacks when it is busy. Never hangs: worst case 503.
    own_key: the reader's own Gemini key. Its limits are theirs, so the shared cooldown is neither read nor set,
    and a rejected key is reported as `own_key_invalid` instead of a server problem."""
    key = own_key or get_settings().gemini_api_key
    r = get_redis()
    models = _models()
    last = "ai_busy"
    for i, model in enumerate(models):
        # Circuit breaker: if this model just told us "slow down", skip it for a while instead of hammering it.
        if not own_key and await r.get(f"ai:cooldown:{model}"):
            continue
        has_next = i < len(models) - 1
        try:
            return await _call_model(model, make_body(model), key, retries=1 if has_next else 2,
                                     parse=parse, fast_fail=has_next)
        except _Busy as e:
            last = e.code
            if not own_key:
                await r.set(f"ai:cooldown:{model}", "1", ex=30)     # rest this model for 30 s, try the next one
        except HTTPException as e:
            if own_key and e.detail == "ai_error":
                raise HTTPException(400, "own_key_invalid") from e
            raise
    raise HTTPException(503, last, headers={"Retry-After": "30"})


async def check_key(key: str) -> None:
    """Cheap test of a reader's own key (lists one model, no tokens used). Raises a friendly code when it can't be used."""
    try:
        r = await _http().get("https://generativelanguage.googleapis.com/v1beta/models", params={"pageSize": 1},
                              headers={"x-goog-api-key": key})
    except httpx.HTTPError:
        raise HTTPException(503, "ai_unreachable")
    if r.status_code in (400, 401, 403, 404):
        raise HTTPException(400, "own_key_invalid")
    if r.status_code not in (200, 429):        # 429 = the key is fine, only its free limit is used up for now
        raise HTTPException(503, "ai_busy")


async def explain_image(jpeg: bytes, hint: str = "", own_key: str | None = None) -> tuple[ExplainResult, bool]:
    """Returns (result, is_demo)."""
    if not own_key and not get_settings().gemini_api_key:
        return ExplainResult.model_validate(demo_result(hint)), True
    return await _ask(lambda model: _body(jpeg, model), own_key=own_key), False


# ---------------------------------------------------------------------------------------------
# Extra languages. The stored result always carries Urdu / Roman Urdu / English. Any other language is made on
# request from the English text: we send only a flat list of strings (no image), so it is fast and cheap.
# ---------------------------------------------------------------------------------------------
LANGUAGES = {
    "ar": "Arabic", "zh": "Chinese (Simplified)", "hi": "Hindi", "es": "Spanish", "fr": "French", "bn": "Bengali",
    "pt": "Portuguese", "ru": "Russian", "ja": "Japanese", "de": "German", "tr": "Turkish", "ko": "Korean",
    "it": "Italian", "id": "Indonesian", "ms": "Malay", "fa": "Persian (Farsi)", "ps": "Pashto",
    "pa": "Punjabi (Shahmukhi script)", "sd": "Sindhi", "sw": "Swahili", "vi": "Vietnamese", "th": "Thai", "nl": "Dutch",
}

TRANSLATE_PROMPT = """Translate each string of this JSON array into {lang}, for ordinary readers: simple, plain words.
NEVER change numbers, dates, names, units or codes; copy them exactly.
Return ONLY a JSON array of strings with exactly {n} items, in the same order.

{items}"""


def _slots(res: dict) -> list[tuple[dict, str, str]]:
    """Every translatable text as (object, source key, target key). The translation goes in the Urdu slot
    ("ur" / "vur"), which the frontend shows as the translation layer; the original ("en" / "o") stays put."""
    out: list[tuple[dict, str, str]] = []
    tris = [res["title"], *res["summary"], res["todo"]["label"], res["todo"]["text"]]
    tris += [x for t in res.get("terms") or [] for x in (t["term"], t["meaning"])]
    if res.get("caution"):
        tris.append(res["caution"])
    out += [(t, "en", "ur") for t in tris]
    for line in res["lines"]:
        out.append((line, "en", "ur"))
        if line.get("ven"):
            out.append((line, "ven", "vur"))
        out += [(c, "en", "ur") for c in line.get("cols") or []]
    return [x for x in out if (x[0].get(x[1]) or "").strip()]


async def translate(result: ExplainResult, lang: str, own_key: str | None = None) -> ExplainResult:
    """The same result with every translation slot rewritten in `lang` (a LANGUAGES code)."""
    if not own_key and not get_settings().gemini_api_key:
        raise HTTPException(503, "ai_error")
    res = result.model_dump()
    slots = _slots(res)
    items = [obj[src] for obj, src, _ in slots]

    def parse(arr):
        if not isinstance(arr, list) or len(arr) != len(items) or not all(isinstance(x, str) for x in arr):
            raise ValueError("wrong length")
        return arr

    def body(model: str) -> dict:
        prompt = TRANSLATE_PROMPT.format(lang=LANGUAGES[lang], n=len(items), items=json.dumps(items, ensure_ascii=False))
        return {"contents": [{"parts": [{"text": prompt}]}],
                "generationConfig": {"responseMimeType": "application/json", "temperature": 0.2,
                                     "maxOutputTokens": 8192, "thinkingConfig": _thinking(model)}}

    for (obj, _, dst), text in zip(slots, await _ask(body, parse, own_key)):
        obj[dst] = text
        obj["ro" if dst == "ur" else "vro"] = text
    return ExplainResult.model_validate(res)
