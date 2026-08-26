def test_create_widget_unauthorized(client):
    resp = client.post("/api/v1/widgets", json={
        "title": "Unauthorized Widget",
        "widget_type": "signup_form"
    })
    assert resp.status_code == 401

def test_widget_crud_success(client, tenant_a):
    # 1. Create Widget
    create_resp = client.post("/api/v1/widgets", headers=tenant_a["headers"], json={
        "title": "Newsletter Lead Form",
        "description": "Sign up for updates",
        "widget_type": "signup_form",
        "button_text": "Subscribe Now",
        "fields": [
            {"name": "email", "label": "Email", "type": "email", "required": True}
        ]
    })
    assert create_resp.status_code == 201
    w_data = create_resp.json()
    assert w_data["title"] == "Newsletter Lead Form"
    assert "embed_snippet" in w_data
    assert f'data-widget-id="{w_data["id"]}"' in w_data["embed_snippet"]
    widget_id = w_data["id"]

    # 2. List Widgets
    list_resp = client.get("/api/v1/widgets", headers=tenant_a["headers"])
    assert list_resp.status_code == 200
    assert len(list_resp.json()) == 1

    # 3. Get Widget
    get_resp = client.get(f"/api/v1/widgets/{widget_id}", headers=tenant_a["headers"])
    assert get_resp.status_code == 200
    assert get_resp.json()["id"] == widget_id

    # 4. Update Widget
    update_resp = client.put(f"/api/v1/widgets/{widget_id}", headers=tenant_a["headers"], json={
        "title": "Updated Lead Form",
        "button_text": "Join VIP List"
    })
    assert update_resp.status_code == 200
    assert update_resp.json()["title"] == "Updated Lead Form"
    assert update_resp.json()["button_text"] == "Join VIP List"

    # 5. Delete Widget
    del_resp = client.delete(f"/api/v1/widgets/{widget_id}", headers=tenant_a["headers"])
    assert del_resp.status_code == 204

    # Verify deletion
    verify_resp = client.get(f"/api/v1/widgets/{widget_id}", headers=tenant_a["headers"])
    assert verify_resp.status_code == 404
