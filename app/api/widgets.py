from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy.orm import Session
from typing import List

from app.database import get_db
from app.models.user import User
from app.models.widget import Widget
from app.schemas.widget import WidgetCreate, WidgetUpdate, WidgetOut
from app.services.auth_service import get_current_user

router = APIRouter(prefix="/api/v1/widgets", tags=["Widget Management (Authenticated)"])

def generate_snippet(request: Request, widget_id: str) -> str:
    base_url = str(request.base_url).rstrip("/")
    return f'<script src="{base_url}/widget.js" data-widget-id="{widget_id}" defer></script>'

@router.post("", response_model=WidgetOut, status_code=status.HTTP_201_CREATED)
def create_widget(
    widget_in: WidgetCreate,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    widget = Widget(
        user_id=current_user.id,
        title=widget_in.title,
        description=widget_in.description,
        widget_type=widget_in.widget_type,
        button_text=widget_in.button_text,
    )
    widget.fields = [f.model_dump() for f in widget_in.fields]
    db.add(widget)
    db.commit()
    db.refresh(widget)
    
    snippet = generate_snippet(request, widget.id)
    out_dict = WidgetOut.model_validate(widget).model_dump()
    out_dict["embed_snippet"] = snippet
    return out_dict

@router.get("", response_model=List[WidgetOut])
def list_widgets(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    # Multi-tenant isolation: filter strictly by current_user.id
    widgets = db.query(Widget).filter(Widget.user_id == current_user.id).all()
    results = []
    for w in widgets:
        out = WidgetOut.model_validate(w).model_dump()
        out["embed_snippet"] = generate_snippet(request, w.id)
        results.append(out)
    return results

@router.get("/{widget_id}", response_model=WidgetOut)
def get_widget(
    widget_id: str,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    # Multi-tenant isolation check
    widget = db.query(Widget).filter(Widget.id == widget_id, Widget.user_id == current_user.id).first()
    if not widget:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Widget not found or access denied")
    
    out = WidgetOut.model_validate(widget).model_dump()
    out["embed_snippet"] = generate_snippet(request, widget.id)
    return out

@router.put("/{widget_id}", response_model=WidgetOut)
def update_widget(
    widget_id: str,
    widget_in: WidgetUpdate,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    # Multi-tenant isolation check
    widget = db.query(Widget).filter(Widget.id == widget_id, Widget.user_id == current_user.id).first()
    if not widget:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Widget not found or access denied")

    update_data = widget_in.model_dump(exclude_unset=True)
    if "fields" in update_data and update_data["fields"] is not None:
        widget.fields = [f.model_dump() if hasattr(f, "model_dump") else f for f in update_data.pop("fields")]
    
    for key, value in update_data.items():
        setattr(widget, key, value)

    db.commit()
    db.refresh(widget)

    out = WidgetOut.model_validate(widget).model_dump()
    out["embed_snippet"] = generate_snippet(request, widget.id)
    return out

@router.delete("/{widget_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_widget(
    widget_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    # Multi-tenant isolation check
    widget = db.query(Widget).filter(Widget.id == widget_id, Widget.user_id == current_user.id).first()
    if not widget:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Widget not found or access denied")
    
    db.delete(widget)
    db.commit()
    return None
