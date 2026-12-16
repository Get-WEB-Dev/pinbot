import random
from datetime import datetime, timezone
from urllib.parse import urlparse
from . import ai, db, dupes, sources

# Starting pages. Open each in your browser; replace any that do not load.
SEEDS = [
    "https://www.nhs.uk/conditions/baby/",
    "https://www.nhs.uk/pregnancy/",
    "https://www.unicef.org/parenting/",
    "https://www.healthychildren.org/English/ages-stages/baby/Pages/default.aspx",
]

CATEGORIES = ["Newborn essentials", "Baby hygiene", "Feeding education", "Parenting preparation",
              "Postpartum organization", "Baby routines", "New-parent checklists"]

SYSTEM = f"""You find Pinterest content ideas for first-time mothers using ONLY the supplied page text.
Return JSON: {{"topics": [{{"title": str, "category": one of {CATEGORIES}, "risk": "low|medium|high",
"notes": str}}]}}
Rules:
- Suggest up to 2 distinct, useful topics the page text clearly supports.
- notes = 2-4 sentences in your OWN words, containing only facts stated in the page text.
- risk high = safe sleep, fever, breathing, dehydration, medication, feeding complications, emergencies.
- Only suggest topics relevant to pregnancy, newborns (0-3 months) or the first year of life. Ignore toddlers, older children and general family topics.
- If the page has nothing suitable, return {{"topics": []}}."""


def discover(max_pages: int = 2) -> int:
    sb = db.client()
    existing = [t["title"] for t in sb.table("topics").select("title").limit(500).execute().data
                if t.get("title")]
    scanned = {s["url"] for s in sb.table("sources").select("url,last_scanned").execute().data
               if s.get("last_scanned")}

    pool = []
    for seed in random.sample(SEEDS, len(SEEDS)):
        try:
            pool += sources.fetch_links(seed)
        except Exception as e:
            db.log("warning", f"Seed page unavailable {seed}: {str(e)[:150]}")
        if len(pool) >= 40:
            break
    candidates = [u for u in dict.fromkeys(pool) if u not in scanned]
    random.shuffle(candidates)
    db.log("info", f"Found {len(candidates)} unscanned candidate pages")

    added, pages = 0, 0
    for url in candidates:
        if pages >= max_pages:
            break
        try:
            text = sources.fetch_text(url)
        except Exception:
            continue  # page too short, blocked, or not text; try the next one
        try:
            result = ai.ask_json(SYSTEM, f"Page URL: {url}\n\nPage text:\n{text}")
        except Exception as e:
            db.log("error", f"AI extraction failed: {str(e)[:300]}")
            break  # likely a quota problem, stop instead of burning requests

        pages += 1
        host = urlparse(url).hostname or "web"
        sb.table("sources").upsert(
            {"name": host, "url": url, "status": "active",
             "last_scanned": datetime.now(timezone.utc).isoformat()},
            on_conflict="url").execute()

        for t in result.get("topics", []):
            title = (t.get("title") or "").strip()
            if not title or dupes.is_duplicate(title, existing):
                continue
            cat = t.get("category") if t.get("category") in CATEGORIES else "Parenting preparation"
            risk = t.get("risk") if t.get("risk") in ("low", "medium", "high") else "medium"
            sb.table("topics").insert({
                "title": title, "category": cat, "risk": risk,
                "source_name": host, "source_url": url,
                "excerpt": t.get("notes", ""), "status": "active",
                "fingerprint": dupes.fingerprint(title),
            }).execute()
            existing.append(title)
            added += 1
            db.log("info", f"Topic discovered: {title} ({host})")

    db.log("info", f"Discovery finished: {added} new topic(s) from {pages} page(s)")
    return added