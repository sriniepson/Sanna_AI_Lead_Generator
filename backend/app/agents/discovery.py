"""Agent 1: Lead Discovery. Source adapters are pluggable."""
from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import datetime, timezone

import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..config import OVERPASS_URL, USER_AGENT
from ..models import DiscoveryRun, Lead
from ..schemas import DiscoveryRequest, RawCompany
from ..services.deduplication import dedupe_key, normalize_domain

# Industry preset -> OSM tag filters (key, value-regex)
INDUSTRY_TAGS: dict[str, list[tuple[str, str]]] = {
    "Healthcare & Clinics": [("amenity", "clinic|dentist|doctors|hospital"), ("healthcare", ".+")],
    "Real Estate": [("office", "estate_agent|property_management")],
    "Education & Coaching": [("amenity", "school|college|language_school|training|music_school")],
    "Restaurants & Hospitality": [("amenity", "restaurant|cafe"), ("tourism", "hotel|guest_house")],
    "Retail & D2C": [("shop", "clothes|jewelry|furniture|electronics|boutique|gift")],
    "Manufacturing & Industrial": [("craft", ".+"), ("industrial", ".+"), ("office", "company")],
    "Professional Services": [("office", "lawyer|accountant|consulting|financial|insurance|architect")],
    "Fitness & Wellness": [("leisure", "fitness_centre|sports_centre"), ("shop", "beauty|hairdresser"), ("amenity", "spa")],
    "Automotive": [("shop", "car|car_repair|motorcycle|tyres")],
}


class SourceAdapter(ABC):
    name: str

    @abstractmethod
    def search(self, req: DiscoveryRequest) -> list[RawCompany]: ...


class OverpassAdapter(SourceAdapter):
    """OpenStreetMap via Overpass API: open data (ODbL), no key required."""
    name = "OpenStreetMap"

    def _query(self, req: DiscoveryRequest) -> str:
        filters = INDUSTRY_TAGS.get(req.industry, [("office", ".+")])
        parts = []
        for k, v in filters:
            for el in ("node", "way"):
                parts.append(f'{el}["{k}"~"^({v})$"]["name"](area.a);')
        return (
            f'[out:json][timeout:60];area["name"~"^({req.city}|Bangalore)$"]["boundary"="administrative"]->.a;'
            f'({"".join(parts)});out center tags {max(req.limit * 20, 300)};'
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
                source_name=self.name,
                source_url=f"https://www.openstreetmap.org/{el['type']}/{el['id']}",
            ))
        # Prefer records that have a website (more researchable), keep order otherwise
        out.sort(key=lambda c: c.website is None)
        return out


ADAPTERS: dict[str, SourceAdapter] = {"openstreetmap": OverpassAdapter()}


def run_discovery(db: Session, req: DiscoveryRequest, adapter_key: str = "openstreetmap") -> DiscoveryRun:
    adapter = ADAPTERS[adapter_key]
    run = DiscoveryRun(industry=req.industry, city=req.city, keywords=req.keywords, source_name=adapter.name)
    db.add(run)
    db.commit()
    try:
        companies = adapter.search(req)
        run.fetched = len(companies)
        seen = set(db.scalars(select(Lead.dedupe_key)))
        for c in companies:
            if run.saved >= req.limit:
                break
            try:
                key = dedupe_key(c.company_name, req.city, c.website)
                if key in seen:
                    run.duplicates += 1
                    continue
                seen.add(key)
                db.add(Lead(
                    company_name=c.company_name, industry=req.industry, city=req.city, state="Karnataka",
                    company_website=c.website, domain=normalize_domain(c.website), dedupe_key=key,
                    source_name=c.source_name, source_url=c.source_url,
                    discovered_at=datetime.now(timezone.utc),
                    public_business_email=c.email, public_business_phone=c.phone,
                    contact_verification_status="from_source" if (c.email or c.phone) else "not_checked",
                ))
                run.saved += 1
            except Exception:
                run.failed += 1
        run.status = "completed"
    except Exception as e:  # network/source failure must be logged, not crash
        run.status, run.error = "failed", str(e)[:500]
    db.commit()
    return run
