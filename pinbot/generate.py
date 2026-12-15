from datetime import datetime, timedelta, timezone
from . import config, db, ai, dupes

def eligible_topics(sb):
    cutoff = (datetime.now(timezone.utc) - timedelta(days=config.TOPIC_COOLDOWN_DAYS)).isoformat()
    rows = (sb.table("topics").select("*").eq("status", "active")
            .or_(f"last_used.is.null,last_used.lt.{cutoff}")
            .order("last_used", desc=False, nullsfirst=True).limit(100).execute().data)
    # balance across categories: one per category first
    picked, seen = [], set()
    for t in rows:
        if t.get("category") not in seen:
            picked.append(t); seen.add(t.get("category"))
    for t in rows:
        if t not in picked:
            picked.append(t)
    return picked

def run():
    sb = db.client()
    db.log("info", "Generation run started")
    existing = [r["pin_title"] for r in
                sb.table("pins").select("pin_title").order("created_at", desc=True).limit(300).execute().data]
    made = 0
    for topic in eligible_topics(sb):
        if made >= config.PINS_PER_RUN:
            break
        if not topic.get("source_url") or "example" in topic["source_url"]:
            db.log("warning", f"Skipped topic without real source: {topic['title']}")
            continue
        try:
            data = ai.generate(topic, existing)
        except Exception as e:
            db.log("error", f"Generation failed for '{topic['title']}': {e}")
            continue
        if dupes.is_duplicate(data["pin_title"], existing):
            db.log("warning", f"Near-duplicate title skipped: {data['pin_title']}")
            continue
        risk = max([topic.get("risk","low"), data["risk"]],
                   key=["low","medium","high"].index)
        sb.table("pins").insert({
            "topic_id": topic["id"],
            "pin_title": data["pin_title"],
            "pin_description": data["pin_description"],
            "link": topic["source_url"],
            "payload": data,
            "keywords": [data["primary_keyword"]] + data["related_keywords"],
            "title_fingerprint": dupes.fingerprint(data["pin_title"]),
            "risk": risk,
            "status": "pending_review",   # always manual approval for now
        }).execute()
        sb.table("topics").update({
            "last_used": datetime.now(timezone.utc).isoformat(),
            "fingerprint": dupes.fingerprint(topic["title"]),
        }).eq("id", topic["id"]).execute()
        existing.append(data["pin_title"])
        made += 1
        db.log("info", f"Draft created: {data['pin_title']} (risk {risk})")
    db.log("info", f"Generation run finished: {made} draft(s)")

if __name__ == "__main__":
    run()