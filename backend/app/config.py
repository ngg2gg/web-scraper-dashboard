import os

from dotenv import load_dotenv

load_dotenv()
DATABASE = os.getenv("DATABASE_URL", "sqlite:///pilot.db")
REDIS = os.getenv("REDIS_URL", "redis://localhost:6379/0")
DEMO = os.getenv("DEMO_MODE", "true").lower() == "true"
SHOP = os.getenv("DEMO_ORIGIN", "http://127.0.0.1:8181").rstrip("/")
ORIGINS = {
    v.strip().rstrip("/")
    for v in os.getenv("ALLOWED_ORIGINS", "").split(",")
    if v.strip()
}
if DEMO:
    ORIGINS.add(SHOP)
AGENT = "PricePilotBot"
GAP = max(2, int(os.getenv("REQUEST_INTERVAL", "2")))
