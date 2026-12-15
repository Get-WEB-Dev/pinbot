import os, json, pathlib
from datetime import date
import requests
from jinja2 import Environment, FileSystemLoader
from playwright.sync_api import sync_playwright
import db, tg

ROOT = pathlib.Path(__file__).parent
BRAND = os.getenv("BRAND_NAME", "YourBrand")
MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
LINK_BASE = os.getenv("PIN_LINK_BASE", "https://example.github.io/blog")   # your destination site
AUTO_APPROVE_LOW = os.getenv("AUTO_APPROVE_LOW", "false").lower() == "true"
N = int(os.getenv("PINS_PER_RUN", "3"))

def pick_topics():
    # least recently used first, so topics rotate and don't repeat
    return db.select("topics", order="last_used.asc.nullsfirst", limit=N)

def ask_gemini(topics):
    prompt = (
        "You write Pinterest poster text for parents. Use ONLY the excerpt given for each topic. "
        "Paraphrase it; add no medical claims of your own. Return a JSON array, one object per topic, "
        "same order, keys: id, headline (max 8 words), points (3-5 strings, max 12 words each; empty array "
        "for myth_fact), myth and fact (only for myth_fact, else empty strings), "
        "pin_title (max 90 chars), pin_description (max 300 chars).\n\n"
        + json.dumps([{k: t[k] for k in ("id", "template", "excerpt")} for t in topics])
    )
    r = requests.post(
        f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent",
        params={"key": os.environ["GEMINI_API_KEY"]},
        json={"contents": [{"parts": [{"text": prompt}]}],
              "generationConfig": {"responseMimeType": "application/json", "temperature": 0.4}},
        timeout=90)
    r.raise_for_status()
    return json.loads(r.json()["candidates"][0]["content"]["parts"][0]["text"])

def main():
    topics = pick_topics()
    if not topics:
        tg.alert("Generate job: topic bank is empty"); return
    by_id = {t["id"]: t for t in topics}
    items = ask_gemini(topics)

    tpl = Environment(loader=FileSystemLoader(ROOT / "templates")).get_template("poster.html")
    today = date.today().isoformat()

    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1000, "height": 1500})
        for it in items:
            t = by_id[it["id"]]
            page.set_content(tpl.render(brand=BRAND, tag="Parenting tips",
                                        template=t["template"], source_name=t["source_name"], **it))
            png = page.screenshot()
            url = db.upload_png(f"{today}/{t['id']}.png", png)

            auto = AUTO_APPROVE_LOW and t["risk"] == "low"
            pin = db.insert("pins", {
                "topic_id": t["id"], "pin_title": it["pin_title"],
                "pin_description": it["pin_description"],
                "link": f"{LINK_BASE}/{t['id']}", "payload": it,
                "image_url": url, "risk": t["risk"],
                "status": "approved" if auto else "pending"})
            db.update("topics", {"id": t["id"]}, {"last_used": db.now()})
            if not auto:
                tg.preview(pin)
        browser.close()
    db.log("info", f"generated {len(items)} pins")

if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        db.log("error", f"generate failed: {e}")
        tg.alert(f"❌ generate failed: {e}")
        raise