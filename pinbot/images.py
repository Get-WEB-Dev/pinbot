import time
from urllib.parse import urlparse
import requests
from . import config, db, graphics


def build_content(pin: dict) -> dict:
    data = pin.get("payload") or {}
    host = (urlparse(pin.get("link") or "").hostname or "").replace("www.", "")
    points = [str(x) for x in (data.get("supporting_points") or [])][:4]
    if not points:
        raise ValueError("No supporting points to draw")
    return {
        "brand": config.BRAND_NAME,
        "headline": data.get("graphic_headline") or pin["pin_title"],
        "points": points,
        "cta": data.get("call_to_action") or "Save this for later",
        "source": f"Source: {host}" if host else "",
    }


def upload(sb, png: bytes, pin_id: str) -> str:
    path = f"pins/{pin_id}-{int(time.time())}.png"   # unique name, never overwrites
    bucket = sb.storage.from_("posters")
    bucket.upload(path, png, {"content-type": "image/png", "upsert": "false"})
    url = bucket.get_public_url(path).rstrip("?")
    r = requests.head(url, timeout=30, allow_redirects=True)
    if r.status_code != 200:
        raise RuntimeError(f"Uploaded image not reachable (HTTP {r.status_code})")
    return url


def attach_image(sb, pin: dict) -> str:
    recent = [r["design"] for r in
              sb.table("pins").select("design").order("created_at", desc=True).limit(8).execute().data
              if r.get("design")]
    template, palette = graphics.pick_design(recent)
    png = graphics.render(build_content(pin), template, palette)
    url = upload(sb, png, str(pin["id"]))
    sb.table("pins").update({"image_url": url, "design": f"{template}:{palette}"}).eq("id", pin["id"]).execute()
    db.log("info", f"Graphic created ({template}/{palette}) for '{pin['pin_title']}'")
    return url