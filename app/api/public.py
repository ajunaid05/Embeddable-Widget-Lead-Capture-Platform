from fastapi import APIRouter, Depends, HTTPException, Request, Response, status, BackgroundTasks, Header, Body
from fastapi.responses import FileResponse, JSONResponse
from sqlalchemy.orm import Session
import os
import json
import logging
import re
from typing import Dict, Any, Optional

from app.database import get_db
from app.models.widget import Widget
from app.models.submission import Submission
from app.schemas.widget import PublicWidgetConfig
from app.schemas.submission import SubmissionOut, SubmissionCreate
from app.services.rate_limiter import rate_limiter
from app.services.geo_enrichment import enrich_ip
from app.services.notification import safe_background_notification_worker

logger = logging.getLogger(__name__)

router = APIRouter(tags=["Public API & Widget Delivery"])

def get_client_ip(request: Request) -> str:
    x_forwarded_for = request.headers.get("X-Forwarded-For")
    if x_forwarded_for:
        return x_forwarded_for.split(",")[0].strip()
    return request.client.host if request.client else "127.0.0.1"

# 1. Widget Embed Script Delivery
@router.get(
    "/widget.js",
    response_class=FileResponse,
    responses={
        200: {
            "content": {"application/javascript": {}},
            "description": "Returns the embeddable JavaScript widget loader script."
        }
    }
)
def get_widget_script():
    script_path = os.path.join(os.path.dirname(__file__), "..", "static", "widget.js")
    if not os.path.exists(script_path):
        raise HTTPException(status_code=404, detail="Widget script not found")
    
    response = FileResponse(script_path, media_type="application/javascript")
    response.headers["Cache-Control"] = "public, max-age=86400"
    return response

# 2. Public Config Delivery
@router.get("/api/v1/public/widgets/{widget_id}/config", response_model=PublicWidgetConfig)
def get_public_widget_config(widget_id: str, response: Response, db: Session = Depends(get_db)):
    widget = db.query(Widget).filter(Widget.id == widget_id, Widget.is_active == True).first()
    if not widget:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Widget not found or inactive")
    
    response.headers["Cache-Control"] = "public, max-age=60"
    response.headers["Access-Control-Allow-Origin"] = "*"
    return widget

# 3. CORS Preflight Handler
@router.options("/api/v1/public/widgets/{widget_id}/submissions")
def cors_preflight_submissions(widget_id: str):
    headers = {
        "Access-Control-Allow-Origin": "*",
        "Access-Control-Allow-Methods": "POST, OPTIONS",
        "Access-Control-Allow-Headers": "Content-Type, Authorization, X-Requested-With, Idempotency-Key",
        "Access-Control-Max-Age": "86400",
    }
    return Response(content="", status_code=204, headers=headers)

# 4. Public Form Submission Endpoint
@router.post("/api/v1/public/widgets/{widget_id}/submissions", status_code=status.HTTP_201_CREATED)
async def create_public_submission(
    widget_id: str,
    request: Request,
    response: Response,
    background_tasks: BackgroundTasks,
    payload: Optional[SubmissionCreate] = Body(
        None,
        openapi_examples={
            "default": {
                "summary": "Sample Submission Payload",
                "value": {
                    "data": {
                        "full_name": "Testing Probe 2",
                        "email": "test@example.com"
                    },
                    "website_hp": ""
                }
            }
        }
    ),
    idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"),
    db: Session = Depends(get_db)
):
    client_ip = get_client_ip(request)
    
    # Add CORS response headers for cross-origin callers
    response.headers["Access-Control-Allow-Origin"] = "*"

    # A. Idempotency Check (Shared Requirement #5)
    if idempotency_key:
        existing_sub = db.query(Submission).filter(
            Submission.widget_id == widget_id,
            Submission.user_agent.contains(f"Idempotency-Key:{idempotency_key}")
        ).first()
        if existing_sub:
            logger.info(f"Idempotent duplicate submission request intercepted for key {idempotency_key}")
            return {
                "status": "success",
                "submission_id": existing_sub.id,
                "widget_id": existing_sub.widget_id,
                "idempotent_replay": True,
                "geo": {
                    "country": existing_sub.country,
                    "city": existing_sub.city,
                    "geo_provider": existing_sub.geo_provider
                },
                "created_at": existing_sub.created_at
            }

    # B. Rate Limiting Check
    rate_limit_key = f"sub:{client_ip}:{widget_id}"
    allowed, remaining = rate_limiter.is_allowed(rate_limit_key)
    if not allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Rate limit exceeded. Please try again in 1 minute.",
            headers={"Retry-After": "60"}
        )

    # C. Widget Existence & Status Check
    widget = db.query(Widget).filter(Widget.id == widget_id, Widget.is_active == True).first()
    if not widget:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Widget not found or inactive")

    # D. Payload Extraction & Boundary Validation
    try:
        raw_body = await request.json()
    except Exception:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid JSON body")

    if not isinstance(raw_body, dict):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Payload must be a JSON object")

    # Extract honeypot spam field
    honeypot_value = raw_body.pop("website_hp", None)
    if honeypot_value:
        logger.warning(f"Spam submission blocked by honeypot for widget {widget_id} from IP {client_ip}")
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Spam submission detected")

    payload_data = raw_body.get("data", raw_body)
    if not payload_data or not isinstance(payload_data, dict):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Submission data payload missing or invalid")

    # E. Per-Widget Field Validation (Required-fields, Types & Email Format)
    widget_fields = widget.fields if isinstance(widget.fields, list) else []

    # 1. Required-field check against widget.fields configuration
    required_names = {
        f["name"] for f in widget_fields
        if isinstance(f, dict) and f.get("name") and f.get("required")
    }
    missing_fields = [
        name for name in sorted(required_names)
        if name not in payload_data or payload_data[name] is None or (isinstance(payload_data[name], str) and not payload_data[name].strip())
    ]
    if missing_fields:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Missing required field(s): {missing_fields}"
        )

    # 2. Type and format validation per field
    EMAIL_REGEX = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"
    for field_def in widget_fields:
        if not isinstance(field_def, dict) or "name" not in field_def:
            continue
        name = field_def["name"]
        field_type = field_def.get("type", "text")

        if name not in payload_data or payload_data[name] is None:
            continue

        val = payload_data[name]

        if field_type in ("checkbox", "boolean"):
            if not isinstance(val, bool):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Field '{name}' must be a boolean"
                )
        else:
            if not isinstance(val, str):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Field '{name}' must be a string"
                )
            if field_type == "email" and val:
                if not re.match(EMAIL_REGEX, val.strip()):
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=f"Field '{name}' must be a valid email address"
                    )

    # F. Geo Enrichment (3-Tier Fallback Chain)
    geo_info = await enrich_ip(client_ip)

    # F. Store Submission in Database
    ua_string = request.headers.get("User-Agent", "")
    if idempotency_key:
        ua_string = f"{ua_string} Idempotency-Key:{idempotency_key}"

    submission = Submission(
        widget_id=widget.id,
        user_id=widget.user_id,
        ip_address=client_ip,
        country=geo_info.get("country", "Unknown"),
        city=geo_info.get("city", "Unknown"),
        region=geo_info.get("region", "Unknown"),
        isp=geo_info.get("isp", "Unknown"),
        geo_provider=geo_info.get("geo_provider", "none"),
        user_agent=ua_string
    )
    submission.payload = payload_data

    db.add(submission)
    db.commit()
    db.refresh(submission)

    # G. Background Worker Job Off Request Path (Shared Requirement #3)
    background_tasks.add_task(
        safe_background_notification_worker,
        submission_id=submission.id,
        widget_title=widget.title,
        payload=payload_data
    )

    return {
        "status": "success",
        "submission_id": submission.id,
        "widget_id": widget.id,
        "geo": {
            "country": submission.country,
            "city": submission.city,
            "geo_provider": submission.geo_provider
        },
        "created_at": submission.created_at
    }
