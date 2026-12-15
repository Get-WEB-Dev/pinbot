from datetime import datetime, timezone
from . import ai, db, dupes, sources

CATEGORIES = ["Newborn essentials", "Baby hygiene", "Feeding education", "Parenting preparation",
              "Postpartum organization", "Baby routines", "New-parent checklists"]

SYSTEM = f"""You find Pinterest content ideas for first-time mothers using ONLY the supplied page text.
Return JSON: {{"topics": [{{"title": str, "category": one of {CATEGORIES}, "risk": "low|medium|high",
"notes": str}}]}}
Rules:
- Suggest up to 3 distinct, useful topics the page text clearly supports.
- notes = 2-4 sentences in your OWN words, containing only facts stated in the page text.
- risk high = safe sleep, fever, breathing, dehydration, medication, feeding complications, emergencies.
- If the page has nothing suitable, return {{"topics": []}}."""


def discover(max_sources: int = 3):
    sb = db.client()
    srcs = (sb.table("sources").select("*").eq("status", "active")
            .order("last_scanned", desc=False, nullsfirst=True).limit(max_sources).execute().data)
    if not srcs:
        db.log("warning", "No active sources. Add trusted pages to the sources table.")
        return 0
    existing = [t["title"] for t in sb.table("topics").select("title").limit(500).execute().data if t.get("title")]
    added = 0
    for s in srcs:
        try:
            text = sources.fetch_text(s["url"])
            result = ai.ask_json(SYSTEM, f"Page URL: {s['url']}\n\nPage text:\n{text}")
        except Exception as e:
            db.log("error", f"Discovery failed for {s['url']}: {e}")
            continue
        for t in result.get("topics", []):
            title = (t.get("title") or "").strip()
            if not title or dupes.is_duplicate(title, existing):
                continue
            category = t.get("category") if t.get("category") in CATEGORIES else "Parenting preparation"
            sb.table("topics").insert({
                "title": title, "category": category,
                "risk": t.get("risk", "medium") if t.get("risk") in ("low", "medium", "high") else "medium",
                "source_name": s["name"], "source_url": s["url"],
                "excerpt": t.get("notes", ""), "status": "active",
                "fingerprint": dupes.fingerprint(title),
            }).execute()
            existing.append(title)
            added += 1
            db.log("info", f"Topic discovered: {title}")
        sb.table("sources").update({"last_scanned": datetime.now(timezone.utc).isoformat()}).eq("id", s["id"]).execute()
    return added