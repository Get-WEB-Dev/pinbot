from . import db, images


def run():
    sb = db.client()
    pins = (sb.table("pins").select("*").is_("image_url", "null")
            .neq("status", "rejected").limit(20).execute().data)
    db.log("info", f"{len(pins)} pin(s) need a graphic")
    for pin in pins:
        try:
            images.attach_image(sb, pin)
        except Exception as e:
            db.log("error", f"Graphic failed for '{pin.get('pin_title')}': {str(e)[:300]}")


if __name__ == "__main__":
    run()