import os
from dotenv import load_dotenv

load_dotenv()

def need(name: str) -> str:
    v = os.getenv(name)
    if not v:
        raise RuntimeError(f"Missing environment variable: {name}")
    return v

SUPABASE_URL = lambda: need("SUPABASE_URL")
SUPABASE_SERVICE_KEY = lambda: need("SUPABASE_SERVICE_KEY")
GEMINI_API_KEY = lambda: need("GEMINI_API_KEY")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.0-flash")
PINS_PER_RUN = int(os.getenv("PINS_PER_RUN", "3"))
TOPIC_COOLDOWN_DAYS = int(os.getenv("TOPIC_COOLDOWN_DAYS", "30"))
AUTO_APPROVE_LOW_RISK = os.getenv("AUTO_APPROVE_LOW_RISK", "false").lower() == "true"
GEMINI_MIN_GAP = float(os.getenv("GEMINI_MIN_GAP_SECONDS", "13"))
BRAND_NAME = os.getenv("BRAND_NAME", "Little Steps")