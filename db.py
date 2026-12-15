import os, requests
from datetime import datetime, timezone

URL = os.environ["SUPABASE_URL"].rstrip("/")
KEY = os.environ["SUPABASE_SERVICE_KEY"]
H = {"apikey": KEY, "Authorization": f"Bearer {KEY}", "Content-Type": "application/json"}

def now():
    return datetime.now(timezone.utc).isoformat()

def select(table, **params):
    r = requests.get(f"{URL}/rest/v1/{table}", headers=H, params=params, timeout=30)
    r.raise_for_status()
    return r.json()

def insert(table, row):
    r = requests.post(f"{URL}/rest/v1/{table}", timeout=30,
                      headers={**H, "Prefer": "return=representation"}, json=row)
    r.raise_for_status()
    return r.json()[0]

def upsert(table, rows):
    r = requests.post(f"{URL}/rest/v1/{table}", timeout=30,
                      headers={**H, "Prefer": "resolution=merge-duplicates"}, json=rows)
    r.raise_for_status()

def update(table, match, row):
    """Returns the updated rows. Empty list means nothing matched (used to 'claim' a pin safely)."""
    params = {k: f"eq.{v}" for k, v in match.items()}
    r = requests.patch(f"{URL}/rest/v1/{table}", params=params, timeout=30,
                       headers={**H, "Prefer": "return=representation"}, json=row)
    r.raise_for_status()
    return r.json()

def upload_png(path, data: bytes):
    r = requests.post(f"{URL}/storage/v1/object/posters/{path}", timeout=60,
                      headers={"apikey": KEY, "Authorization": f"Bearer {KEY}",
                               "Content-Type": "image/png", "x-upsert": "true"}, data=data)
    r.raise_for_status()
    return f"{URL}/storage/v1/object/public/posters/{path}"

def log(level, message):
    print(f"[{level}] {message}")
    try:
        insert("logs", {"level": level, "message": str(message)[:1000]})
    except Exception:
        pass