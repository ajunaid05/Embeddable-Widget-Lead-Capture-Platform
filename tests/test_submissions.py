def test_widget_script_delivery(client):
    resp = client.get("/widget.js")
    assert resp.status_code == 200
    assert "application/javascript" in resp.headers["content-type"]
    assert "Cache-Control" in resp.headers
    assert "public, max-age=86400" in resp.headers["Cache-Control"]

def test_public_config_caching(client, widget_a):
    resp = client.get(f"/api/v1/public/widgets/{widget_a.id}/config")
    assert resp.status_code == 200
    assert "Cache-Control" in resp.headers
    assert "public, max-age=60" in resp.headers["Cache-Control"]
    data = resp.json()
    assert data["id"] == widget_a.id
    assert data["title"] == widget_a.title

def test_cors_preflight(client, widget_a):
    resp = client.options(f"/api/v1/public/widgets/{widget_a.id}/submissions")
    assert resp.status_code == 204
    assert resp.headers.get("Access-Control-Allow-Origin") == "*"
    assert "POST" in resp.headers.get("Access-Control-Allow-Methods")

def test_malformed_payload_rejected(client, widget_a):
    # Invalid JSON string body
    resp = client.post(
        f"/api/v1/public/widgets/{widget_a.id}/submissions",
        content="not a json payload",
        headers={"Content-Type": "application/json"}
    )
    assert resp.status_code == 400

    # Missing submission data
    resp_empty = client.post(
        f"/api/v1/public/widgets/{widget_a.id}/submissions",
        json={}
    )
    assert resp_empty.status_code == 400

def test_oversized_payload_rejected(client, widget_a):
    # Generate > 100 KB payload
    large_string = "A" * (1024 * 105)
    resp = client.post(
        f"/api/v1/public/widgets/{widget_a.id}/submissions",
        json={"data": {"email": "test@example.com", "huge_text": large_string}}
    )
    assert resp.status_code == 413
    assert "exceeds maximum allowed limit" in resp.json()["detail"]

def test_valid_submission_stored(client, widget_a):
    resp = client.post(
        f"/api/v1/public/widgets/{widget_a.id}/submissions",
        json={"data": {"email": "visitor@acme.com", "full_name": "Acme Visitor"}}
    )
    assert resp.status_code == 201
    res_data = resp.json()
    assert res_data["status"] == "success"
    assert "submission_id" in res_data
    assert res_data["widget_id"] == widget_a.id

def test_per_widget_dynamic_field_validation(client, widget_a):
    # 1. Missing required field 'email'
    resp_missing = client.post(
        f"/api/v1/public/widgets/{widget_a.id}/submissions",
        json={"data": {"full_name": "No Email User"}}
    )
    assert resp_missing.status_code == 400
    assert "Missing required field(s)" in resp_missing.json()["detail"]

    # 2. Invalid email format
    resp_bad_email = client.post(
        f"/api/v1/public/widgets/{widget_a.id}/submissions",
        json={"data": {"email": "not-an-email"}}
    )
    assert resp_bad_email.status_code == 400
    assert "must be a valid email address" in resp_bad_email.json()["detail"]

    # 3. Invalid data type (int instead of str)
    resp_bad_type = client.post(
        f"/api/v1/public/widgets/{widget_a.id}/submissions",
        json={"data": {"email": 12345}}
    )
    assert resp_bad_type.status_code == 400
    assert "must be a string" in resp_bad_type.json()["detail"]

