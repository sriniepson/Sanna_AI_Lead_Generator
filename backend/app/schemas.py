from pydantic import BaseModel, Field


class DiscoveryRequest(BaseModel):
    industry: str
    country: str = "India"
    state: str = ""
    city: str = ""
    keywords: list[str] = Field(default_factory=list)
    limit: int = Field(50, ge=1, le=500)
    adapter: str = "all"


class RawCompany(BaseModel):
    """Output contract of a SourceAdapter / input of persistence."""
    company_name: str
    website: str | None = None
    phone: str | None = None
    email: str | None = None
    city: str | None = None
    state: str | None = None
    country: str | None = None
    source_name: str
    source_url: str
