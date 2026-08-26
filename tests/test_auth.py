def test_register_and_login(client):
    # Register tenant
    reg_resp = client.post("/api/v1/auth/register", json={
        "email": "new_tenant@example.com",
        "password": "SecurePassword123!"
    })
    assert reg_resp.status_code == 201
    reg_data = reg_resp.json()
    assert reg_data["email"] == "new_tenant@example.com"
    assert "id" in reg_data

    # Duplicate registration should fail with 400
    dup_resp = client.post("/api/v1/auth/register", json={
        "email": "new_tenant@example.com",
        "password": "SecurePassword123!"
    })
    assert dup_resp.status_code == 400

    # Login
    login_resp = client.post("/api/v1/auth/login", data={
        "username": "new_tenant@example.com",
        "password": "SecurePassword123!"
    })
    assert login_resp.status_code == 200
    token_data = login_resp.json()
    assert "access_token" in token_data
    assert token_data["token_type"] == "bearer"

def test_tenant_isolation_widgets(client, tenant_a, tenant_b, widget_a):
    # Tenant A should be able to get their widget
    resp_a = client.get(f"/api/v1/widgets/{widget_a.id}", headers=tenant_a["headers"])
    assert resp_a.status_code == 200
    assert resp_a.json()["id"] == widget_a.id

    # Tenant B trying to access Tenant A's widget MUST be rejected with 404 / access denied
    resp_b = client.get(f"/api/v1/widgets/{widget_a.id}", headers=tenant_b["headers"])
    assert resp_b.status_code == 404

    # Tenant B trying to update Tenant A's widget MUST fail
    update_resp = client.put(
        f"/api/v1/widgets/{widget_a.id}",
        headers=tenant_b["headers"],
        json={"title": "Hacked Title"}
    )
    assert update_resp.status_code == 404

    # Tenant B trying to delete Tenant A's widget MUST fail
    del_resp = client.delete(f"/api/v1/widgets/{widget_a.id}", headers=tenant_b["headers"])
    assert del_resp.status_code == 404

def test_tenant_isolation_submissions(client, tenant_a, tenant_b, widget_a):
    # Submit form for Tenant A's widget
    sub_resp = client.post(
        f"/api/v1/public/widgets/{widget_a.id}/submissions",
        json={"data": {"email": "user@example.com"}}
    )
    assert sub_resp.status_code == 201

    # Tenant A sees submission in their dashboard
    dash_a = client.get("/api/v1/dashboard/submissions", headers=tenant_a["headers"])
    assert dash_a.status_code == 200
    assert len(dash_a.json()) == 1

    # Tenant B MUST NOT see Tenant A's submission
    dash_b = client.get("/api/v1/dashboard/submissions", headers=tenant_b["headers"])
    assert dash_b.status_code == 200
    assert len(dash_b.json()) == 0
