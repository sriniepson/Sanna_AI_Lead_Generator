from pydantic import BaseModel, Field


class DiscoveryRequest(BaseModel):
    industry: str
    city: str = "Bengaluru"
    keywords: list[str] = Field(default_factory=list)
    limit: int = Field(25, ge=1, le=200)


class RawCompany(BaseModel):
    """Output contract of a SourceAdapter / input of persistence."""
    company_name: str
    website: str | None = None
    phone: str | None = None
    email: str | None = None
    source_name: str
    source_url: str
