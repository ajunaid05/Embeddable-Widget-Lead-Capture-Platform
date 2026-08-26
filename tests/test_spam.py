def test_honeypot_field_blocks_bot(client, widget_a, db_session):
    # Spam bot populates hidden honeypot field website_hp
    bot_payload = {
        "data": {
            "email": "spammer@botnet.com",
            "message": "Cheap pills online!"
        },
        "website_hp": "http://spam-link.com"
    }

    resp = client.post(
        f"/api/v1/public/widgets/{widget_a.id}/submissions",
        json=bot_payload
    )

    # Must return 400 Bad Request
    assert resp.status_code == 400
    assert "Spam submission detected" in resp.json()["detail"]

    # Verify submission was NOT stored in database
    from app.models.submission import Submission
    submission_count = db_session.query(Submission).filter(Submission.widget_id == widget_a.id).count()
    assert submission_count == 0
