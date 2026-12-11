"""Agent 1: Lead Discovery. Pluggable free-tier adapters (DuckDuckGo Web + OpenStreetMap Overpass)."""
from __future__ import annotations

import re
from abc import ABC, abstractmethod
from datetime import datetime, timezone
from urllib.parse import urlparse

import httpx
from ddgs import DDGS
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..config import OVERPASS_URL, USER_AGENT
from ..models import DiscoveryRun, Lead
from ..schemas import DiscoveryRequest, RawCompany
from ..services.deduplication import dedupe_key, normalize_domain

INDUSTRY_TAGS: dict[str, list[tuple[str, str]]] = {
    "Healthcare & Clinics": [("amenity", "clinic|dentist|doctors|hospital"), ("healthcare", ".+")],
    "Real Estate": [("office", "estate_agent|property_management")],
    "Education & Coaching": [("amenity", "school|college|language_school|training|music_school")],
    "Restaurants & Hospitality": [("amenity", "restaurant|cafe"), ("tourism", "hotel|guest_house")],
    "Retail & D2C": [("shop", "clothes|jewelry|furniture|electronics|boutique|gift")],
    "Manufacturing & Industrial": [("craft", ".+"), ("industrial", ".+"), ("office", "company")],
    "Professional Services": [("office", "lawyer|accountant|consulting|financial|insurance|architect")],
    "IT & SaaS": [("office", "it|software|telecommunication|company")],
    "Fitness & Wellness": [("leisure", "fitness_centre|sports_centre"), ("shop", "beauty|hairdresser"), ("amenity", "spa")],
    "Automotive": [("shop", "car|car_repair|motorcycle|tyres")],
}

CITY_ALIASES = {
    "bengaluru": "Bengaluru|Bangalore",
    "mumbai": "Mumbai|Bombay",
    "delhi": "Delhi|New Delhi",
    "chennai": "Chennai|Madras",
    "kolkata": "Kolkata|Calcutta",
}

AGGREGATOR_DOMAINS = {
    "justdial.com", "practo.com", "sulekha.com", "indiamart.com", "tradeindia.com",
    "yelp.com", "tripadvisor.com", "tripadvisor.in", "facebook.com", "instagram.com",
    "linkedin.com", "youtube.com", "twitter.com", "x.com", "wikipedia.org",
    "glassdoor.com", "glassdoor.co.in", "ambitionbox.com", "zaubacorp.com",
    "tofler.in", "clutch.co", "goodfirms.co", "yellowpages.com", "zomato.com",
    "swiggy.com", "magicbricks.com", "99acres.com", "housing.com", "shiksha.com",
    "collegedunia.com", "urbancompany.com", "g2.com", "capterra.com", "reddit.com",
}


class SourceAdapter(ABC):
    name: str

    @abstractmethod
    def search(self, req: DiscoveryRequest) -> list[RawCompany]: ...


class OverpassAdapter(SourceAdapter):
    """OpenStreetMap via Overpass API: global open data (ODbL), ₹0 cost."""
    name = "OpenStreetMap"

    def _query(self, req: DiscoveryRequest) -> str:
        filters = INDUSTRY_TAGS.get(req.industry, [("office", ".+")])
        parts = [f'{el}["{k}"~"^({v})$"]["name"](area.a);'
                 for k, v in filters for el in ("node", "way")]
        target = (req.city or req.state or req.country or "India").strip()
        pattern = CITY_ALIASES.get(target.lower(), re.escape(target))
        cap = min(max(req.limit * 10, 300), 2500)
        return (
            f'[out:json][timeout:60];area["name"~"^({pattern})$",i]["boundary"="administrative"]->.a;'
            f'({"".join(parts)});out center tags {cap};'
        )

    def search(self, req: DiscoveryRequest) -> list[RawCompany]:
        urls = [OVERPASS_URL, "https://overpass.kumi.systems/api/interpreter"]
        last_err: Exception | None = None
        for url in urls:
            try:
                r = httpx.post(url, data={"data": self._query(req)},
                               headers={"User-Agent": USER_AGENT}, timeout=90)
                r.raise_for_status()
                break
            except httpx.HTTPError as e:
                last_err = e
        else:
            assert last_err is not None
            raise last_err
        out: list[RawCompany] = []
        kws = [k.lower() for k in req.keywords]
        for el in r.json().get("elements", []):
            t = el.get("tags", {})
            name = t.get("name")
            if not name:
                continue
            if kws and not any(k in (name + " " + " ".join(t.values())).lower() for k in kws):
                continue
            site = t.get("website") or t.get("contact:website") or t.get("url")
            out.append(RawCompany(
                company_name=name.strip(),
                website=site,
                phone=t.get("phone") or t.get("contact:phone"),
                email=t.get("email") or t.get("contact:email"),
                city=t.get("addr:city") or req.city or None,
                state=t.get("addr:state") or req.state or None,
                country=req.country,
                source_name=self.name,
                source_url=f"https://www.openstreetmap.org/{el['type']}/{el['id']}",
            ))
        out.sort(key=lambda c: c.website is None)
        return out


class DuckDuckGoAdapter(SourceAdapter):
    """Free global web search via DuckDuckGo: no API key required, ₹0 cost."""
    name = "WebSearch"

    def search(self, req: DiscoveryRequest) -> list[RawCompany]:
        loc_parts = [p.strip() for p in (req.city, req.state, req.country) if p and p.strip()]
        loc = " ".join(loc_parts) or "India"
        kw_str = " ".join(req.keywords)
        industry_term = req.industry.replace("&", " ")
        queries = [
            f'"{industry_term}" {loc} {kw_str} official website'.strip(),
            f'{industry_term} company in {loc} {kw_str} contact email'.strip(),
            f'{industry_term} services {loc} {kw_str}'.strip(),
        ]
        if req.keywords:
            for kw in req.keywords[:3]:
                queries.append(f'{kw} {loc} company website')

        seen_domains: set[str] = set()
        out: list[RawCompany] = []
        per_query = min(max(req.limit, 30), 60)
        with DDGS() as ddgs:
            for q in queries:
                if len(out) >= req.limit * 2:
                    break
                try:
                    results = list(ddgs.text(q, max_results=per_query))
                except Exception:
                    continue
                for r in results:
                    href = r.get("href") or ""
                    dom = normalize_domain(href)
                    if not dom or dom in seen_domains:
                        continue
                    if any(dom == agg or dom.endswith("." + agg) for agg in AGGREGATOR_DOMAINS):
                        continue
                    seen_domains.add(dom)
                    parsed = urlparse(href)
                    root_site = f"{parsed.scheme or 'https'}://{parsed.netloc}"
                    raw_title = (r.get("title") or dom).split(" - ")[0].split(" | ")[0].strip()
                    out.append(RawCompany(
                        company_name=raw_title[:120] or dom,
                        website=root_site,
                        city=req.city or None,
                        state=req.state or None,
                        country=req.country,
                        source_name=self.name,
                        source_url=href,
                    ))
        return out


ADAPTERS: dict[str, SourceAdapter] = {
    "duckduckgo": DuckDuckGoAdapter(),
    "openstreetmap": OverpassAdapter(),
}


def run_discovery(db: Session, req: DiscoveryRequest, adapter_key: str | None = None) -> DiscoveryRun:
    key_choice = (adapter_key or req.adapter or "all").lower()
    keys = ["duckduckgo", "openstreetmap"] if key_choice == "all" else [key_choice]
    source_label = "WebSearch + OpenStreetMap" if len(keys) > 1 else ADAPTERS[keys[0]].name
    run = DiscoveryRun(
        industry=req.industry,
        country=req.country,
        state=req.state,
        city=req.city,
        keywords=req.keywords,
        source_name=source_label,
    )
    db.add(run)
    db.commit()
    try:
        companies: list[RawCompany] = []
        errors: list[str] = []
        for k in keys:
            try:
                companies.extend(ADAPTERS[k].search(req))
            except Exception as e:
                errors.append(f"{k}: {str(e)[:200]}")
        if not companies and errors:
            raise RuntimeError("; ".join(errors))
        run.fetched = len(companies)
        seen = set(db.scalars(select(Lead.dedupe_key)))
        for c in companies:
            if run.saved >= req.limit:
                break
            try:
                city_val = c.city or req.city or req.state or req.country
                key = dedupe_key(c.company_name, city_val, c.website)
                if key in seen:
                    run.duplicates += 1
                    continue
                seen.add(key)
                db.add(Lead(
                    company_name=c.company_name,
                    industry=req.industry,
                    city=c.city or req.city,
                    state=c.state or req.state,
                    country=c.country or req.country,
                    company_website=c.website,
                    domain=normalize_domain(c.website),
                    dedupe_key=key,
                    source_name=c.source_name,
                    source_url=c.source_url,
                    discovered_at=datetime.now(timezone.utc),
                    public_business_email=c.email,
                    public_business_phone=c.phone,
                    contact_verification_status="from_source" if (c.email or c.phone) else "not_checked",
                ))
                run.saved += 1
            except Exception:
                run.failed += 1
        run.status = "completed"
        if errors:
            run.error = "; ".join(errors)[:500]
    except Exception as e:
        run.status, run.error = "failed", str(e)[:500]
    db.commit()
    return run
