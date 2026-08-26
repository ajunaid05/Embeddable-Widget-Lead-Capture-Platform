from pydantic import BaseModel, Field
from datetime import datetime
from typing import Dict, Any, Optional

class SubmissionCreate(BaseModel):
    # Dynamic field responses passed as key-value pairs
    data: Dict[str, Any]
    website_hp: Optional[str] = Field(None, description="Honeypot field for bot detection")

class SubmissionOut(BaseModel):
    id: str
    widget_id: str
    data: Dict[str, Any]
    ip_address: Optional[str] = None
    country: str
    city: str
    region: str
    isp: str
    geo_provider: str
    created_at: datetime

    class Config:
        from_attributes = True
