from datetime import datetime, timedelta, timezone
from . import config, db, ai, dupes, discovery, sources, verify, images

RISK_ORDER = ["low", "medium", "high"]


def eligible_topics(sb):
    cutoff = (datetime.now(timezone.utc) - timedelta(days=config.TOPIC_COOLDOWN_DAYS)).isoformat()
    rows = (sb.table("topics").select("*").eq("status", "active")
            .or_(f"last_used.is.null,last_used.lt.{cutoff}")
            .order("last_used", desc=False, nullsfirst=True).limit(100).execute().data)
    picked, seen = [], set()
    for t in rows:
        if t.get("category") not in seen:
            picked.append(t)
            seen.add(t.get("category"))
    for t in rows:
        if t not in picked:
            picked.append(t)
    return picked


def run():
    sb = db.client()
    db.log("info", "Generation run started")

    topics = eligible_topics(sb)
    if len(topics) < 3:
        db.log("info", "Few topics available, running discovery")
        discovery.discover()
        topics = eligible_topics(sb)

    existing = [r["pin_title"] for r in
                sb.table("pins").select("pin_title").order("created_at", desc=True).limit(300).execute().data
                if r.get("pin_title")]
    made = 0
    for topic in topics:
        if made >= config.PINS_PER_RUN:
            break
        url = topic.get("source_url") or ""
        if not url or "example" in url:
            db.log("warning", f"Skipped topic without real source: {topic['title']}")
            continue

        try:
            source_text = sources.fetch_text(url)
            data = ai.generate(topic, existing)
        except Exception as e:
            db.log("error", f"Generation failed for '{topic['title']}': {str(e)[:300]}")
            continue

        if dupes.is_duplicate(data["pin_title"], existing):
            db.log("warning", f"Near-duplicate title skipped: {data['pin_title']}")
            continue

        try:
            check = verify.verify(data, source_text)
        except Exception as e:
            db.log("error", f"Verification error for '{data['pin_title']}': {str(e)[:300]}")
            continue

        risk = max([topic.get("risk", "low"), data["risk"]], key=RISK_ORDER.index)

        if not check["passed"]:
            status, error = "rejected", "Failed automatic fact-check against source"
        elif config.AUTO_APPROVE_LOW_RISK and risk == "low":
            status, error = "approved", None
        else:
            status, error = "pending_review", None

        res = sb.table("pins").insert({
            "topic_id": topic["id"],
            "pin_title": data["pin_title"],
            "pin_description": data["pin_description"],
            "link": url,
            "payload": data,
            "keywords": [data["primary_keyword"]] + data["related_keywords"],
            "title_fingerprint": dupes.fingerprint(data["pin_title"]),
            "risk": risk,
            "status": status,
            "verified": bool(check["passed"]),
            "verification": check,
            "error": error,
            "approved_at": datetime.now(timezone.utc).isoformat() if status == "approved" else None,
        }).execute()
        pin = res.data[0]

        # Graphic (skipped for pins that failed the fact-check)
        if status != "rejected":
            try:
                images.attach_image(sb, pin)
            except Exception as e:
                db.log("error", f"Graphic failed for '{data['pin_title']}': {str(e)[:300]}")
                if status == "approved":   # never approve a pin without an image
                    sb.table("pins").update({"status": "pending_review", "approved_at": None,
                                             "error": "Graphic missing"}).eq("id", pin["id"]).execute()
                    status = "pending_review"

        sb.table("topics").update({
            "last_used": datetime.now(timezone.utc).isoformat(),
            "fingerprint": dupes.fingerprint(topic["title"]),
        }).eq("id", topic["id"]).execute()

        existing.append(data["pin_title"])
        made += 1
        db.log("info", f"Pin '{data['pin_title']}' -> {status} (risk {risk})")

    db.log("info", f"Generation run finished: {made} pin(s) processed")


if __name__ == "__main__":
    run()