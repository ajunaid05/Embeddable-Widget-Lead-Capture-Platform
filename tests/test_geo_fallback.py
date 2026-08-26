import pytest
from unittest.mock import patch, MagicMock, AsyncMock
import httpx
from app.services import geo_enrichment

@pytest.mark.asyncio
async def test_geo_provider_a_success():
    mock_client = AsyncMock()
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {
        "status": "success",
        "country": "United States",
        "city": "San Francisco",
        "regionName": "California",
        "isp": "Cloudflare Inc"
    }
    mock_client.get.return_value = mock_response

    result = await geo_enrichment.fetch_geo_provider_a(mock_client, "1.1.1.1")
    assert result["country"] == "United States"
    assert result["city"] == "San Francisco"
    assert result["geo_provider"] == "ip-api.com"

@pytest.mark.asyncio
async def test_geo_provider_a_down_b_answers():
    # Mock Provider A failing and Provider B succeeding
    with patch("app.services.geo_enrichment.fetch_geo_provider_a", side_effect=ValueError("Provider A Down")):
        with patch("app.services.geo_enrichment.fetch_geo_provider_b") as mock_b:
            mock_b.return_value = {
                "country": "Canada",
                "city": "Toronto",
                "region": "Ontario",
                "isp": "Rogers Communications",
                "geo_provider": "ipapi.co"
            }
            res = await geo_enrichment.enrich_ip("8.8.8.8")
            assert res["country"] == "Canada"
            assert res["city"] == "Toronto"
            assert res["geo_provider"] == "ipapi.co"

def test_geo_all_providers_down_degrades_gracefully(client, widget_a):
    # Mock both providers throwing errors
    with patch("app.services.geo_enrichment.fetch_geo_provider_a", side_effect=Exception("Provider A Down")):
        with patch("app.services.geo_enrichment.fetch_geo_provider_b", side_effect=Exception("Provider B Down")):
            resp = client.post(
                f"/api/v1/public/widgets/{widget_a.id}/submissions",
                json={"data": {"email": "visitor@acme.com"}}
            )
            # Submission MUST STILL SUCCEED with 201 Created!
            assert resp.status_code == 201
            res_data = resp.json()
            assert res_data["status"] == "success"
            assert res_data["geo"]["geo_provider"] == "none"
