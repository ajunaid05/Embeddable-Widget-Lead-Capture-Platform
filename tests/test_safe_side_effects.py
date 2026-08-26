from unittest.mock import patch

def test_email_side_effect_failure_does_not_block_submission(client, widget_a):
    # Simulate secondary notification service raising an unexpected exception
    with patch("app.services.notification.send_submission_notification") as mock_notify:
        mock_notify.side_effect = Exception("SMTP Server Connection Refused")

        resp = client.post(
            f"/api/v1/public/widgets/{widget_a.id}/submissions",
            json={
                "data": {"email": "resilient_user@example.com"}
            }
        )

        # Submission MUST STILL succeed with HTTP 201 Created and return stored ID
        assert resp.status_code == 201
        res_data = resp.json()
        assert res_data["status"] == "success"
        assert "submission_id" in res_data
