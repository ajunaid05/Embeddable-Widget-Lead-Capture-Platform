import uuid
import json
from datetime import datetime, timezone
from sqlalchemy import Column, String, Boolean, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from app.database import Base

def generate_uuid():
    return str(uuid.uuid4())

class Widget(Base):
    __tablename__ = "widgets"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    user_id = Column(String(36), ForeignKey("users.id"), nullable=False, index=True)
    
    title = Column(String(255), nullable=False)
    description = Column(String(500), nullable=True)
    widget_type = Column(String(50), default="signup_form")  # signup_form, cta, popover
    button_text = Column(String(100), default="Submit")
    fields_json = Column(Text, nullable=False, default='[{"name":"email","label":"Email Address","type":"email","required":true}]')
    is_active = Column(Boolean, default=True)
    
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    owner = relationship("User", back_populates="widgets")
    submissions = relationship("Submission", back_populates="widget", cascade="all, delete-orphan")

    @property
    def fields(self):
        try:
            return json.loads(self.fields_json) if self.fields_json else []
        except Exception:
            return []

    @fields.setter
    def fields(self, value):
        self.fields_json = json.dumps(value)
