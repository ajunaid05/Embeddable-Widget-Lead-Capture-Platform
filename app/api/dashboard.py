from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import List

from app.database import get_db
from app.models.user import User
from app.models.widget import Widget
from app.models.submission import Submission
from app.schemas.dashboard import DashboardStats, CountryStat
from app.schemas.submission import SubmissionOut
from app.services.auth_service import get_current_user

router = APIRouter(prefix="/api/v1/dashboard", tags=["Owner Dashboard (Authenticated)"])

@router.get("/stats", response_model=DashboardStats)
def get_dashboard_stats(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    total_widgets = db.query(Widget).filter(Widget.user_id == current_user.id).count()
    active_widgets = db.query(Widget).filter(Widget.user_id == current_user.id, Widget.is_active == True).count()
    total_submissions = db.query(Submission).filter(Submission.user_id == current_user.id).count()

    # Geo breakdown query
    country_query = (
        db.query(Submission.country, func.count(Submission.id).label("count"))
        .filter(Submission.user_id == current_user.id)
        .group_by(Submission.country)
        .order_by(func.count(Submission.id).desc())
        .limit(10)
        .all()
    )

    top_countries = [CountryStat(country=row[0] or "Unknown", count=row[1]) for row in country_query]

    return DashboardStats(
        total_widgets=total_widgets,
        active_widgets=active_widgets,
        total_submissions=total_submissions,
        top_countries=top_countries
    )

@router.get("/submissions", response_model=List[SubmissionOut])
def list_submissions(
    widget_id: str = Query(None, description="Optional widget_id filter"),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    query = db.query(Submission).filter(Submission.user_id == current_user.id)
    if widget_id:
        query = query.filter(Submission.widget_id == widget_id)

    submissions = query.order_by(Submission.created_at.desc()).offset(skip).limit(limit).all()
    
    results = []
    for sub in submissions:
        sub_dict = {
            "id": sub.id,
            "widget_id": sub.widget_id,
            "data": sub.payload,
            "ip_address": sub.ip_address,
            "country": sub.country,
            "city": sub.city,
            "region": sub.region,
            "isp": sub.isp,
            "geo_provider": sub.geo_provider,
            "created_at": sub.created_at
        }
        results.append(sub_dict)

    return results
