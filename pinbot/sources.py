from urllib.parse import urlparse, urljoin, urldefrag
import requests
from bs4 import BeautifulSoup

ALLOWED_DOMAINS = (
    "nhs.uk", "who.int", "unicef.org", "cdc.gov",
    "healthychildren.org", "medlineplus.gov", "nichd.nih.gov",
)
HEADERS = {"User-Agent": "PinbotResearch/1.0 (personal content research)"}


def domain_ok(url: str) -> bool:
    host = (urlparse(url).hostname or "").lower()
    return any(host == d or host.endswith("." + d) for d in ALLOWED_DOMAINS)


def fetch_text(url: str, limit: int = 14000) -> str:
    if not domain_ok(url):
        raise ValueError(f"Domain not on the trusted list: {url}")
    r = requests.get(url, headers=HEADERS, timeout=30)
    r.raise_for_status()
    soup = BeautifulSoup(r.text, "html.parser")
    for tag in soup(["script", "style", "nav", "footer", "header", "aside", "form"]):
        tag.decompose()
    text = " ".join(soup.get_text(" ").split())
    if len(text) < 300:
        raise ValueError("Page had too little readable text")
    return text[:limit]

    

TOPIC_WORDS = ("baby", "newborn", "pregnan", "breastfe", "feeding", "postnatal", "postpartum",
               "parent", "infant", "nappy", "diaper", "birth", "toddler")
SKIP_WORDS = ("emergenc", "crisis", "conflict", "refugee", "covid", "disaster", "war",
              "toddler", "teen", "adolescen", "school", "disabilit")


def fetch_links(url: str) -> list[str]:
    """Return trusted-domain links on a page that look relevant to babies and parenting."""
    if not domain_ok(url):
        raise ValueError(f"Domain not on the trusted list: {url}")
    r = requests.get(url, headers=HEADERS, timeout=30)
    r.raise_for_status()
    soup = BeautifulSoup(r.text, "html.parser")
    out = []
    for a in soup.find_all("a", href=True):
        link = urldefrag(urljoin(url, a["href"]))[0]
        if link.startswith("http") and domain_ok(link) and link != url \
              and any(w in link.lower() for w in TOPIC_WORDS) \
              and not any(w in link.lower() for w in SKIP_WORDS):
         out.append(link)
    return list(dict.fromkeys(out))