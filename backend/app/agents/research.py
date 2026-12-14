"""Agent 2: Deep Research & Enrichment. Multi-page crawl, tech/pixel/PageSpeed audit, MX check."""
from __future__ import annotations

import os
import re
from datetime import datetime, timezone
from urllib.parse import urljoin, urlparse
from urllib.robotparser import RobotFileParser

import dns.resolver
import httpx
from bs4 import BeautifulSoup
from sqlalchemy.orm import Session

from ..config import USER_AGENT
from ..models import Lead

EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
PHONE_RE = re.compile(r"(?:\+?\d{1,3}[\s-]?)?(?:\(?\d{2,4}\)?[\s-]?)?\d{3,5}[\s-]?\d{4,5}")
WA_RE = re.compile(r"(?:wa\.me/|api\.whatsapp\.com/send\?phone=)(\d{8,15})", re.I)
ROLE_PREFIXES = ("info", "contact", "hello", "sales", "enquiry", "enquiries", "support", "admin", "care", "office", "hi")
SOCIALS = ("facebook.com", "instagram.com", "linkedin.com/company", "linkedin.com/in", "twitter.com", "x.com", "youtube.com")
TIMEOUT = httpx.Timeout(10.0)

TECH_SIGNATURES = {
    "WordPress": ("wp-content", "wp-includes"),
    "Shopify": ("cdn.shopify.com", "myshopify.com"),
    "Wix": ("wixstatic.com", "parastorage.com"),
    "Webflow": ("website-files.com", "webflow.com"),
    "Next.js / React": ("__NEXT_DATA__", "_next/static"),
    "Squarespace": ("squarespace.com", "static1.squarespace"),
}
PIXEL_SIGNATURES = {
    "Meta Pixel": ("connect.facebook.net", "fbq("),
    "Google Analytics / Ads": ("googletagmanager.com", "gtag(", "google-analytics.com"),
    "LinkedIn Insight": ("snap.licdn.com",),
}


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


def has_mx_record(email: str) -> bool:
    domain = email.split("@")[-1].strip().lower()
    if not domain:
        return False
    try:
        answers = dns.resolver.resolve(domain, "MX", lifetime=3.0)
        return len(answers) > 0
    except Exception:
        return False


def _pagespeed_mobile(client: httpx.Client, url: str) -> int | None:
    if os.getenv("DISABLE_PAGESPEED", "").lower() in ("1", "true"):
        return None
    try:
        params = {"url": url, "strategy": "mobile", "category": "performance"}
        key = os.getenv("PAGESPEED_API_KEY") or os.getenv("GEMINI_API_KEY")
        if key:
            params["key"] = key
        r = client.get("https://www.googleapis.com/pagespeedonline/v5/runPagespeed", params=params, timeout=12.0)
        if r.status_code != 200:
            return None
        score = r.json().get("lighthouseResult", {}).get("categories", {}).get("performance", {}).get("score")
        return int(round(score * 100)) if score is not None else None
    except Exception:
        return None


def analyse_html(html: str, base_url: str) -> dict:
    soup = BeautifulSoup(html, "html.parser")
    text = soup.get_text(" ", strip=True)
    desc = soup.find("meta", attrs={"name": re.compile("^description$", re.I)})
    emails = {
        e.lower() for e in EMAIL_RE.findall(html)
        if not e.lower().endswith(("png", "jpg", "jpeg", "webp", "svg", "gif", "css", "js"))
    }
    role_emails = sorted(e for e in emails if e.split("@")[0] in ROLE_PREFIXES)
    chosen_email = role_emails[0] if role_emails else (sorted(emails)[0] if emails else None)

    contact = next((urljoin(base_url, a["href"]) for a in soup.find_all("a", href=True)
                    if re.search(r"contact|reach-us|enquir", a["href"] + " " + a.get_text(), re.I)), None)
    about = next((urljoin(base_url, a["href"]) for a in soup.find_all("a", href=True)
                  if re.search(r"\babout\b|\bteam\b", a["href"] + " " + a.get_text(), re.I)), None)
    careers = next((urljoin(base_url, a["href"]) for a in soup.find_all("a", href=True)
                    if re.search(r"career|jobs|hiring", a["href"] + " " + a.get_text(), re.I)), None)

    socials = sorted({a["href"] for a in soup.find_all("a", href=True) if any(s in a["href"] for s in SOCIALS)})[:6]
    wa_matches = WA_RE.findall(html)
    phones = [p.strip() for p in PHONE_RE.findall(text) if sum(c.isdigit() for c in p) >= 10]
    tech = [name for name, sigs in TECH_SIGNATURES.items() if any(s in html for s in sigs)]
    pixels = [name for name, sigs in PIXEL_SIGNATURES.items() if any(s in html for s in sigs)]

    return {
        "title": soup.title.get_text(strip=True)[:200] if soup.title else None,
        "description": desc.get("content", "").strip()[:400] if desc else None,
        "has_viewport": soup.find("meta", attrs={"name": re.compile("^viewport$", re.I)}) is not None,
        "has_form": soup.find("form") is not None,
        "word_count": len(text.split()),
        "email": chosen_email,
        "phone": phones[0] if phones else None,
        "whatsapp": wa_matches[0] if wa_matches else None,
        "contact_url": contact,
        "about_url": about,
        "hiring": bool(careers or re.search(r"we['’]?re hiring|join our team|open positions", text, re.I)),
        "socials": socials,
        "tech_stack": tech,
        "ad_pixels": pixels,
    }


def _merge_subpage(client: httpx.Client, sub_url: str, base_host: str, home: dict) -> None:
    if not sub_url or urlparse(sub_url).netloc != base_host:
        return
    try:
        if not allowed_by_robots(client, sub_url):
            return
        r = client.get(sub_url)
        if r.status_code >= 400:
            return
        sub = analyse_html(r.text, str(r.url))
        home["email"] = home["email"] or sub["email"]
        home["phone"] = home["phone"] or sub["phone"]
        home["whatsapp"] = home["whatsapp"] or sub["whatsapp"]
        home["has_form"] = home["has_form"] or sub["has_form"]
        home["hiring"] = home["hiring"] or sub["hiring"]
        home["socials"] = sorted(set(home["socials"]) | set(sub["socials"]))[:6]
    except httpx.HTTPError:
        pass


def research_lead(db: Session, lead: Lead, client: httpx.Client | None = None, check_speed: bool = False) -> Lead:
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
        base_host = urlparse(final).netloc
        if not (a["email"] and a["phone"] and a["whatsapp"]):
            _merge_subpage(client, a["contact_url"], base_host, a)
        if not (a["email"] and a["phone"]):
            _merge_subpage(client, a["about_url"], base_host, a)

        lead.website_title, lead.meta_description = a["title"], a["description"]
        lead.tech_stack = a["tech_stack"]
        lead.ad_pixels = a["ad_pixels"]
        if not final.startswith("https"):
            obs.append({"signal": "no_https", "text": "Site is served without HTTPS", "evidence": final})
        if not a["has_viewport"]:
            obs.append({"signal": "no_mobile_viewport", "text": "No mobile viewport tag; likely poor mobile experience", "evidence": final})
        if not a["description"]:
            obs.append({"signal": "no_meta_description", "text": "Missing meta description (weak SEO basics)", "evidence": final})
        if a["word_count"] < 150:
            obs.append({"signal": "thin_content", "text": f"Homepage has only ~{a['word_count']} words of content", "evidence": final})
        if not a["has_form"] and not a["contact_url"]:
            obs.append({"signal": "no_contact_path", "text": "No contact form or contact page link found on site", "evidence": final})
        if a["hiring"]:
            obs.append({"signal": "hiring_signal", "text": "Active hiring / careers page detected (growth signal)", "evidence": final})

        if check_speed:
            ps = _pagespeed_mobile(client, final)
            lead.pagespeed_mobile = ps
            if ps is not None and ps < 50:
                obs.append({"signal": "slow_mobile", "text": f"Slow mobile PageSpeed score ({ps}/100)", "evidence": final})

        lead.contact_page_url = a["contact_url"]
        lead.social_links_if_public = a["socials"]
        if a["email"]:
            lead.public_business_email = a["email"]
        if a["phone"] and not lead.public_business_phone:
            lead.public_business_phone = a["phone"]
        if a["whatsapp"]:
            lead.whatsapp_number = a["whatsapp"]
        elif lead.public_business_phone:
            digits = re.sub(r"\D", "", lead.public_business_phone)
            if len(digits) == 10 and digits[0] in "6789" and (lead.country or "India").lower() == "india":
                lead.whatsapp_number = "91" + digits
            elif len(digits) == 12 and digits.startswith("91") and digits[2] in "6789":
                lead.whatsapp_number = digits
            elif (lead.country or "India").lower() != "india" and len(digits) >= 10:
                lead.whatsapp_number = digits

        if lead.public_business_email:
            lead.email_verification_status = "mx_valid" if has_mx_record(lead.public_business_email) else "mx_invalid"
        else:
            lead.email_verification_status = "not_found"

        lead.contact_verification_status = "verified_on_website" if (a["email"] or a["phone"] or a["whatsapp"]) else (
            lead.contact_verification_status if lead.public_business_phone else "not_found")
        lead.record_status = "researched"
        return lead
    finally:
        lead.website_observations = obs
        db.commit()
        if own:
            client.close()
