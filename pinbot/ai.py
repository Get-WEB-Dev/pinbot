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


def ask_json(system: str, prompt: str, retries: int = 3, temperature: float = 0.4) -> dict:
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{config.GEMINI_MODEL}:generateContent"
    body = {
        "systemInstruction": {"parts": [{"text": system}]},
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"responseMimeType": "application/json", "temperature": temperature},
    }
    last_err = None
    for attempt in range(retries):
        try:
            r = requests.post(url, params={"key": config.GEMINI_API_KEY()}, json=body, timeout=90)
            if r.status_code == 429:
                raise RuntimeError("Gemini rate limit reached")
            r.raise_for_status()
            text = r.json()["candidates"][0]["content"]["parts"][0]["text"]
            return json.loads(text)
        except Exception as e:
            last_err = e
            time.sleep(5 * (attempt + 1))
    raise RuntimeError(f"AI call failed after {retries} tries: {last_err}")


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


def generate(topic: dict, avoid_titles: list[str], retries: int = 3) -> dict:
    prompt = (
        f"Topic: {topic['title']}\nCategory: {topic.get('category')}\n"
        f"Source: {topic.get('source_name')} ({topic.get('source_url')})\n"
        f"Research notes: {topic.get('excerpt')}\n\n"
        f"Do not resemble these existing titles:\n- " + "\n- ".join(avoid_titles[:25])
    )
    last_err = None
    for _ in range(retries):
        try:
            data = ask_json(SYSTEM_RULES, prompt, retries=1, temperature=0.8)
            validate(data)
            return data
        except Exception as e:
            last_err = e
            time.sleep(3)
    raise RuntimeError(f"Generation failed: {last_err}")