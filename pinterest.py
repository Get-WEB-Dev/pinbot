import os, time, base64, requests
from datetime import datetime, timedelta, timezone
from cryptography.fernet import Fernet
import db

API = os.getenv("PINTEREST_API", "https://api.pinterest.com/v5")   # Trial access may require https://api-sandbox.pinterest.com/v5, check the docs
APP_ID = os.getenv("PINTEREST_APP_ID")
APP_SECRET = os.getenv("PINTEREST_APP_SECRET")
F = Fernet(os.environ["TOKEN_ENC_KEY"].encode())

class Permanent(Exception): pass
class Temporary(Exception): pass

def _basic():
    return "Basic " + base64.b64encode(f"{APP_ID}:{APP_SECRET}".encode()).decode()

def save_tokens(d):
    exp = datetime.now(timezone.utc) + timedelta(seconds=int(d["expires_in"]))
    row = {"id": 1, "access_enc": F.encrypt(d["access_token"].encode()).decode(),
           "refresh_enc": F.encrypt(d["refresh_token"].encode()).decode(),
           "expires_at": exp.isoformat()}
    db.upsert("tokens", [row])

def get_access_token():
    rows = db.select("tokens", id="eq.1")
    if not rows:
        raise Permanent("No Pinterest token stored. Run oauth_setup.py first.")
    row = rows[0]
    exp = datetime.fromisoformat(row["expires_at"].replace("Z", "+00:00"))
    if exp - datetime.now(timezone.utc) > timedelta(minutes=10):
        return F.decrypt(row["access_enc"].encode()).decode()
    # refresh
    r = requests.post(f"{API}/oauth/token", timeout=30, headers={"Authorization": _basic()},
                      data={"grant_type": "refresh_token",
                            "refresh_token": F.decrypt(row["refresh_enc"].encode()).decode()})
    if r.status_code != 200:
        raise Permanent(f"Token refresh failed: {r.status_code} {r.text[:200]}")
    d = r.json()
    d.setdefault("refresh_token", F.decrypt(row["refresh_enc"].encode()).decode())
    save_tokens(d)
    return d["access_token"]

def _headers():
    return {"Authorization": f"Bearer {get_access_token()}", "Content-Type": "application/json"}

def find_recent(title):
    """Used after a timeout: did the Pin actually get created?"""
    r = requests.get(f"{API}/pins", headers=_headers(), params={"page_size": 25}, timeout=30)
    if r.status_code == 200:
        for item in r.json().get("items", []):
            if item.get("title") == title:
                return item["id"]
    return None

def create_pin(pin):
    body = {"board_id": os.environ["PINTEREST_BOARD_ID"], "title": pin["pin_title"],
            "description": pin["pin_description"], "link": pin["link"],
            "media_source": {"source_type": "image_url", "url": pin["image_url"]}}
    for attempt in range(3):
        try:
            r = requests.post(f"{API}/pins", headers=_headers(), json=body, timeout=45)
        except requests.RequestException:
            # outcome unknown: check before retrying so we never double-post
            found = find_recent(pin["pin_title"])
            if found:
                return found
            time.sleep(2 ** attempt * 5)
            continue
        if r.status_code in (200, 201):
            return r.json()["id"]
        if r.status_code == 429 or r.status_code >= 500:
            found = find_recent(pin["pin_title"])
            if found:
                return found
            time.sleep(2 ** attempt * 5)
            continue
        raise Permanent(f"{r.status_code}: {r.text[:300]}")
    raise Temporary("Pinterest unavailable after 3 attempts")