from app.services.rate_limiter import rate_limiter

def test_rate_limit_burst_and_recovery(client, widget_a):
    # Set tight limit for testing: 5 requests per minute
    rate_limiter.limit = 5

    # Fire 5 allowed requests
    for i in range(5):
        resp = client.post(
            f"/api/v1/public/widgets/{widget_a.id}/submissions",
            json={"data": {"email": f"user{i}@example.com"}}
        )
        assert resp.status_code == 201

    # 6th request must yield 429 Too Many Requests
    blocked_resp = client.post(
        f"/api/v1/public/widgets/{widget_a.id}/submissions",
        json={"data": {"email": "blocked@example.com"}}
    )
    assert blocked_resp.status_code == 429
    assert "Rate limit exceeded" in blocked_resp.json()["detail"]

    # Reset rate limiter -> system recovers immediately for legitimate traffic
    rate_limiter.clear()
    recovered_resp = client.post(
        f"/api/v1/public/widgets/{widget_a.id}/submissions",
        json={"data": {"email": "recovered@example.com"}}
    )
    assert recovered_resp.status_code == 201
