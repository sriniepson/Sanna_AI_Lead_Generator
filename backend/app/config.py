import os

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./sanna_leads.db")
OVERPASS_URL = os.getenv("OVERPASS_URL", "https://overpass-api.de/api/interpreter")
USER_AGENT = "SannaLeadBot/0.1 (+internal B2B research; contact: sabkimaa007@gmail.com)"
