import json
import time
import requests
from . import config

SYSTEM_RULES = """You write Pinterest content for first-time mothers and newborn care.
Rules:
- Original, useful, natural language. No keyword stuffing, no clickbait.
- Use ONLY the supplied topic and source notes. Do not invent medical claims.
- Never diagnose, never give medication doses, never give individualized emergency advice.
- If the topic touches safe sleep, fever, breathing, dehydration, medication or feeding complications, set risk to "high".
- Title max 100 characters. Description 150-400 characters.
Return JSON only with keys:
pin_title, pin_description, primary_keyword, related_keywords (array), hashtags (array),
graphic_headline, supporting_points (array of 3-4 short strings), call_to_action, risk (low|medium|high)."""

REQUIRED = ["pin_title", "pin_description", "primary_keyword", "related_keywords",
            "hashtags", "graphic_headline", "supporting_points", "call_to_action", "risk"]

_last_call = 0.0


def _post(body: dict, retries: int = 3) -> dict:
    """One place for all Gemini calls: spacing, retries, and readable errors."""
    global _last_call
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{config.GEMINI_MODEL}:generateContent"
    last = None
    for attempt in range(retries):
        wait = config.GEMINI_MIN_GAP - (time.time() - _last_call)
        if wait > 0:
            time.sleep(wait)
        r = requests.post(url, headers={"x-goog-api-key": config.GEMINI_API_KEY()}, json=body, timeout=90)
        _last_call = time.time()
        if r.status_code == 200:
            return r.json()
        last = f"HTTP {r.status_code}: {r.text[:400]}"
        if r.status_code == 429:
            low = r.text.lower()
            if "limit: 0" in low or "perday" in low or "per day" in low:
                break  # daily or zero quota, retrying will not help
            time.sleep(20 * (attempt + 1))
        elif r.status_code in (400, 401, 403, 404):
            break  # configuration problem, retrying will not help
        else:
            time.sleep(5)
    raise RuntimeError(last)


def ask_json(system: str, prompt: str, temperature: float = 0.4) -> dict:
    body = {
        "systemInstruction": {"parts": [{"text": system}]},
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"responseMimeType": "application/json", "temperature": temperature},
    }
    data = _post(body)
    text = data["candidates"][0]["content"]["parts"][0]["text"]
    return json.loads(text)


def validate(d: dict):
    for k in REQUIRED:
        if k not in d or d[k] in (None, "", []):
            raise ValueError(f"missing field: {k}")
    if len(d["pin_title"]) > 100:
        raise ValueError("title too long")
    if len(d["pin_description"]) < 50:
        raise ValueError("description too short")
    if d["risk"] not in ("low", "medium", "high"):
        raise ValueError("bad risk value")


def generate(topic: dict, avoid_titles: list[str], retries: int = 2) -> dict:
    prompt = (
        f"Topic: {topic['title']}\nCategory: {topic.get('category')}\n"
        f"Source: {topic.get('source_name')} ({topic.get('source_url')})\n"
        f"Research notes: {topic.get('excerpt')}\n\n"
        f"Do not resemble these existing titles:\n- " + "\n- ".join(avoid_titles[:25])
    )
    last_err = None
    for _ in range(retries):
        try:
            data = ask_json(SYSTEM_RULES, prompt, temperature=0.8)
            validate(data)
            return data
        except ValueError as e:      # bad AI output, worth one more try
            last_err = e
        except Exception as e:       # API or quota problem, stop now
            raise
    raise RuntimeError(f"Generation failed: {last_err}")


def search_web(query: str) -> list[str]:
    """Optional: Google Search grounding. Needs a plan that includes it."""
    body = {
        "contents": [{"parts": [{"text": f"Search Google for authoritative guidance on: {query}. "
                                         "Prefer NHS, WHO, UNICEF, CDC, HealthyChildren.org."}]}],
        "tools": [{"google_search": {}}],
        "generationConfig": {"temperature": 0.2},
    }
    cand = _post(body)["candidates"][0]
    chunks = cand.get("groundingMetadata", {}).get("groundingChunks", [])
    urls = [c["web"]["uri"] for c in chunks if "web" in c and c["web"].get("uri")]
    if not urls:
        raise RuntimeError("Search returned no sources")
    return urls