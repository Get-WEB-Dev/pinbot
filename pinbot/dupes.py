import hashlib
import re
from difflib import SequenceMatcher

def normalize(text: str) -> str:
    return re.sub(r"[^a-z0-9 ]", "", (text or "").lower()).strip()

def fingerprint(text: str) -> str:
    return hashlib.sha256(normalize(text).encode()).hexdigest()[:32]

def similar(a: str, b: str) -> float:
    return SequenceMatcher(None, normalize(a), normalize(b)).ratio()

def is_duplicate(new_text: str, existing: list[str], threshold: float = 0.75) -> bool:
    return any(similar(new_text, e) >= threshold for e in existing if e)