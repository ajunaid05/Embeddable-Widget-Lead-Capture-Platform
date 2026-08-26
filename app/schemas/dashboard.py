from pydantic import BaseModel
from typing import Dict, List, Any

class CountryStat(BaseModel):
    country: str
    count: int

class DashboardStats(BaseModel):
    total_widgets: int
    active_widgets: int
    total_submissions: int
    top_countries: List[CountryStat]
