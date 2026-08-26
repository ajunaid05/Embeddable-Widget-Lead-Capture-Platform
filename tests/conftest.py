import pytest
import os
import sys
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

# Add root project path to sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.main import app
from app.database import Base, get_db
from app.models.user import User
from app.models.widget import Widget
from app.services.auth_service import get_password_hash, create_access_token
from app.services.rate_limiter import rate_limiter

# Use in-memory SQLite database with StaticPool for fast, isolated, zero-file-lock tests
TEST_DATABASE_URL = "sqlite:///:memory:"

engine = create_engine(
    TEST_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

@pytest.fixture(scope="function")
def db_session():
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    rate_limiter.clear()
    try:
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)

@pytest.fixture(scope="function")
def client(db_session):
    def _override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()

@pytest.fixture
def tenant_a(db_session):
    user = User(
        email="tenant_a@example.com",
        hashed_password=get_password_hash("Password123!")
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    token = create_access_token({"sub": user.id})
    return {"user": user, "token": token, "headers": {"Authorization": f"Bearer {token}"}}

@pytest.fixture
def tenant_b(db_session):
    user = User(
        email="tenant_b@example.com",
        hashed_password=get_password_hash("Password123!")
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    token = create_access_token({"sub": user.id})
    return {"user": user, "token": token, "headers": {"Authorization": f"Bearer {token}"}}

@pytest.fixture
def widget_a(db_session, tenant_a):
    widget = Widget(
        user_id=tenant_a["user"].id,
        title="Tenant A Lead Form",
        description="Demo form for tenant A",
        widget_type="signup_form",
        button_text="Submit",
        is_active=True
    )
    widget.fields = [{"name": "email", "label": "Email Address", "type": "email", "required": True}]
    db_session.add(widget)
    db_session.commit()
    db_session.refresh(widget)
    return widget
