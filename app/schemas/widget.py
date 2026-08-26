from pydantic import BaseModel, Field
from datetime import datetime
from typing import List, Optional

class FormFieldSchema(BaseModel):
    name: str
    label: str
    type: str = "text"  # text, email, textarea, select
    required: bool = True
    options: Optional[List[str]] = None

class WidgetCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = Field(None, max_length=500)
    widget_type: str = Field("signup_form", pattern="^(signup_form|cta|popover)$")
    button_text: str = Field("Submit", max_length=100)
    fields: List[FormFieldSchema] = Field(
        default_factory=lambda: [FormFieldSchema(name="email", label="Email Address", type="email", required=True)]
    )

class WidgetUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = Field(None, max_length=500)
    widget_type: Optional[str] = Field(None, pattern="^(signup_form|cta|popover)$")
    button_text: Optional[str] = Field(None, max_length=100)
    fields: Optional[List[FormFieldSchema]] = None
    is_active: Optional[bool] = None

class WidgetOut(BaseModel):
    id: str
    user_id: str
    title: str
    description: Optional[str] = None
    widget_type: str
    button_text: str
    fields: List[FormFieldSchema]
    is_active: bool
    created_at: datetime
    updated_at: datetime
    embed_snippet: str = ""

    class Config:
        from_attributes = True

class PublicWidgetConfig(BaseModel):
    id: str
    title: str
    description: Optional[str] = None
    widget_type: str
    button_text: str
    fields: List[FormFieldSchema]

    class Config:
        from_attributes = True
