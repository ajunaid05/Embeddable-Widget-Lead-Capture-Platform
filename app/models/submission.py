import uuid
import json
from datetime import datetime, timezone
from sqlalchemy import Column, String, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from app.database import Base

def generate_uuid():
    return str(uuid.uuid4())

class Submission(Base):
    __tablename__ = "submissions"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    widget_id = Column(String(36), ForeignKey("widgets.id"), nullable=False, index=True)
    user_id = Column(String(36), ForeignKey("users.id"), nullable=False, index=True)
    
    payload_json = Column(Text, nullable=False)
    ip_address = Column(String(45), nullable=True)
    country = Column(String(100), default="Unknown")
    city = Column(String(100), default="Unknown")
    region = Column(String(100), default="Unknown")
    isp = Column(String(150), default="Unknown")
    geo_provider = Column(String(50), default="none")
    user_agent = Column(String(500), nullable=True)
    
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    widget = relationship("Widget", back_populates="submissions")
    tenant = relationship("User", back_populates="submissions")

    @property
    def payload(self):
        try:
            return json.loads(self.payload_json) if self.payload_json else {}
        except Exception:
            return {}

    @payload.setter
    def payload(self, value):
        self.payload_json = json.dumps(value)
