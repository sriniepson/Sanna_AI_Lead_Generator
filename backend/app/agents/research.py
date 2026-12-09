"""Agent 2: Research & Enrichment. Deterministic, robots.txt-respecting, bounded."""
from __future__ import annotations

import re
from datetime import datetime, timezone
from urllib.parse import urljoin, urlparse
from urllib.robotparser import RobotFileParser

import httpx
from bs4 import BeautifulSoup
from sqlalchemy.orm import Session

from ..config import USER_AGENT
from ..models import Lead

EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
ROLE_PREFIXES = ("info", "contact", "hello", "sales", "enquiry", "enquiries", "support", "admin", "care", "office")
SOCIALS = ("facebook.com", "instagram.com", "linkedin.com/company", "twitter.com", "x.com", "youtube.com")
TIMEOUT = httpx.Timeout(10.0)


def allowed_by_robots(client: httpx.Client, url: str) -> bool:
    p = urlparse(url)
    rp = RobotFileParser()
    try:
        r = client.get(f"{p.scheme}://{p.netloc}/robots.txt")
        if r.status_code >= 400:
            return True
        rp.parse(r.text.splitlines())
        return rp.can_fetch(USER_AGENT, url)
    except httpx.HTTPError:
        return True


def analyse_html(html: str, base_url: str) -> dict:
    soup = BeautifulSoup(html, "html.parser")
    text = soup.get_text(" ", strip=True)
    desc = soup.find("meta", attrs={"name": re.compile("^description$", re.I)})
    emails = {e.lower() for e in EMAIL_RE.findall(html) if not e.lower().endswith(("png", "jpg", "webp", "svg"))}
    role_emails = sorted(e for e in emails if e.split("@")[0] in ROLE_PREFIXES)
    contact = next((urljoin(base_url, a["href"]) for a in soup.find_all("a", href=True)
                    if re.search(r"contact|reach-us|enquir", a["href"] + a.get_text(), re.I)), None)
    socials = sorted({a["href"] for a in soup.find_all("a", href=True) if any(s in a["href"] for s in SOCIALS)})[:6]
    phones = re.findall(r"(?:\+91[\s-]?)?[6-9]\d{4}[\s-]?\d{5}", text)
    return {
        "title": soup.title.get_text(strip=True)[:200] if soup.title else None,
        "description": desc.get("content", "").strip()[:400] if desc else None,
        "has_viewport": soup.find("meta", attrs={"name": re.compile("^viewport$", re.I)}) is not None,
        "has_form": soup.find("form") is not None,
        "word_count": len(text.split()),
        "email": role_emails[0] if role_emails else None,
        "phone": phones[0] if phones else None,
        "contact_url": contact,
        "socials": socials,
    }


def research_lead(db: Session, lead: Lead, client: httpx.Client | None = None) -> Lead:
    own = client is None
    client = client or httpx.Client(headers={"User-Agent": USER_AGENT}, timeout=TIMEOUT, follow_redirects=True)
    obs: list[dict] = []
    try:
        lead.last_checked_at = datetime.now(timezone.utc)
        if not lead.company_website:
            obs.append({"signal": "no_website", "text": "No website listed in the public source", "evidence": lead.source_url})
            lead.record_status = "researched"
            lead.contact_verification_status = lead.contact_verification_status if lead.public_business_phone else "not_found"
            return lead
        url = lead.company_website if lead.company_website.startswith("http") else "https://" + lead.company_website
        if not allowed_by_robots(client, url):
            obs.append({"signal": "robots_blocked", "text": "robots.txt disallows automated access; not checked", "evidence": url})
            lead.record_status = "researched"
            return lead
        try:
            r = client.get(url)
            r.raise_for_status()
        except httpx.HTTPError as e:
            obs.append({"signal": "fetch_failed", "text": f"Website could not be fetched ({type(e).__name__})", "evidence": url})
            lead.record_status = "research_failed"
            return lead
        final = str(r.url)
        a = analyse_html(r.text, final)
        lead.website_title, lead.meta_description = a["title"], a["description"]
        if not final.startswith("https"):
            obs.append({"signal": "no_https", "text": "Site is served without HTTPS", "evidence": final})
        if not a["has_viewport"]:
            obs.append({"signal": "no_mobile_viewport", "text": "No mobile viewport tag; likely poor mobile experience", "evidence": final})
        if not a["description"]:
            obs.append({"signal": "no_meta_description", "text": "Missing meta description (weak SEO basics)", "evidence": final})
        if a["word_count"] < 150:
            obs.append({"signal": "thin_content", "text": f"Homepage has only ~{a['word_count']} words of content", "evidence": final})
        if not a["has_form"] and not a["contact_url"]:
            obs.append({"signal": "no_contact_path", "text": "No contact form or contact page link found on homepage", "evidence": final})
        lead.contact_page_url = a["contact_url"]
        lead.social_links_if_public = a["socials"]
        if a["email"]:
            lead.public_business_email = a["email"]
        if a["phone"] and not lead.public_business_phone:
            lead.public_business_phone = a["phone"]
        lead.contact_verification_status = "verified_on_website" if (a["email"] or a["phone"]) else (
            lead.contact_verification_status if lead.public_business_phone else "not_found")
        lead.record_status = "researched"
        return lead
    finally:
        lead.website_observations = obs
        db.commit()
        if own:
            client.close()
