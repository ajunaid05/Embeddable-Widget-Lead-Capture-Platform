import httpx
import logging
from typing import Dict, Any
from app.config import settings

logger = logging.getLogger(__name__)

# Private/localhost IP check helper
def is_private_or_local_ip(ip: str) -> bool:
    if not ip or ip in ("127.0.0.1", "::1", "localhost"):
        return True
    if ip.startswith("192.168.") or ip.startswith("10.") or ip.startswith("172.16."):
        return True
    return False

async def fetch_geo_provider_a(client: httpx.AsyncClient, ip: str) -> Dict[str, Any]:
    url = settings.GEO_PROVIDER_A_URL.format(ip=ip)
    response = await client.get(url, timeout=settings.GEO_TIMEOUT_SECONDS)
    if response.status_code == 200:
        data = response.json()
        if data.get("status") == "success" or "country" in data:
            return {
                "country": data.get("country", "Unknown"),
                "city": data.get("city", "Unknown"),
                "region": data.get("regionName", data.get("region", "Unknown")),
                "isp": data.get("isp", "Unknown"),
                "geo_provider": "ip-api.com"
            }
    raise ValueError(f"Provider A failed with status {response.status_code}")

async def fetch_geo_provider_b(client: httpx.AsyncClient, ip: str) -> Dict[str, Any]:
    url = settings.GEO_PROVIDER_B_URL.format(ip=ip)
    response = await client.get(url, timeout=settings.GEO_TIMEOUT_SECONDS)
    if response.status_code == 200:
        data = response.json()
        if "country_name" in data or "country" in data:
            return {
                "country": data.get("country_name", data.get("country", "Unknown")),
                "city": data.get("city", "Unknown"),
                "region": data.get("region", "Unknown"),
                "isp": data.get("org", data.get("asn", "Unknown")),
                "geo_provider": "ipapi.co"
            }
    raise ValueError(f"Provider B failed with status {response.status_code}")

async def enrich_ip(ip: str) -> Dict[str, Any]:
    """
    Provider Fallback Chain:
    1. Provider A (ip-api.com)
    2. Provider B (ipapi.co)
    3. Fallback (Degrades gracefully without breaking submission)
    """
    fallback_data = {
        "country": "Local / Internal" if is_private_or_local_ip(ip) else "Unknown",
        "city": "Unknown",
        "region": "Unknown",
        "isp": "Unknown",
        "geo_provider": "none"
    }

    if is_private_or_local_ip(ip):
        return fallback_data

    async with httpx.AsyncClient() as client:
        # Try Provider A
        try:
            return await fetch_geo_provider_a(client, ip)
        except Exception as e:
            logger.warning(f"Geo Provider A failed for IP {ip}: {e}. Falling back to Provider B.")

        # Try Provider B
        try:
            return await fetch_geo_provider_b(client, ip)
        except Exception as e:
            logger.warning(f"Geo Provider B failed for IP {ip}: {e}. Falling back to graceful degradation.")

    # All providers failed -> return fallback
    return fallback_data
