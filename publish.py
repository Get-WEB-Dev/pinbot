import db, tg, pinterest as pin

def main():
    queue = db.select("pins", status="eq.approved", order="id.asc", limit=1)
    if not queue:
        tg.alert("📭 Publish job: no approved Pins in the queue"); return
    p = queue[0]

    # claim it BEFORE calling Pinterest, so two runs can never post the same Pin
    if not db.update("pins", {"id": p["id"], "status": "approved"}, {"status": "publishing"}):
        return
    try:
        pin_id = pin.create_pin(p)
        db.update("pins", {"id": p["id"]},
                  {"status": "published", "pinterest_pin_id": pin_id, "published_at": db.now()})
        db.log("info", f"published pin #{p['id']} -> {pin_id}")
    except pin.Temporary as e:
        db.update("pins", {"id": p["id"]}, {"status": "approved", "error": str(e)})   # try again next slot
        db.log("warn", f"temporary failure #{p['id']}: {e}")
        tg.alert(f"⚠️ Temporary failure on #{p['id']}, will retry next slot: {e}")
    except Exception as e:
        db.update("pins", {"id": p["id"]}, {"status": "failed", "error": str(e)})
        db.log("error", f"permanent failure #{p['id']}: {e}")
        tg.alert(f"❌ Pin #{p['id']} failed permanently: {e}")

if __name__ == "__main__":
    main()