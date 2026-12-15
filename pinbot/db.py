from supabase import create_client
from . import config

_client = None

def client():
    global _client
    if _client is None:
        _client = create_client(config.SUPABASE_URL(), config.SUPABASE_SERVICE_KEY())
    return _client

def log(level: str, message: str):
    try:
        client().table("logs").insert({"level": level, "message": message[:1000]}).execute()
    except Exception as e:
        print("log failed:", e)
    print(f"[{level}] {message}")