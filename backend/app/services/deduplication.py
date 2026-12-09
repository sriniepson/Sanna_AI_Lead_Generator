import re
from urllib.parse import urlparse


def normalize_domain(url: str | None) -> str | None:
    if not url:
        return None
    url = url.strip()
    if "://" not in url:
        url = "https://" + url
    host = (urlparse(url).hostname or "").lower()
    host = re.sub(r"^www\.", "", host)
    return host or None


def normalize_name(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", name.lower()).strip()


def dedupe_key(name: str, city: str, website: str | None) -> str:
    domain = normalize_domain(website)
    return f"d:{domain}" if domain else f"n:{normalize_name(name)}|{city.lower()}"
