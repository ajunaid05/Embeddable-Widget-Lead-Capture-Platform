import sys
import os

# Add root directory to sys.path
sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))

from app.database import SessionLocal, engine, Base
from app.models import User, Widget, Submission
from app.services.auth_service import get_password_hash
import json

def seed():
    print("Initializing database tables...")
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()
    try:
        # 1. Clear existing seed data
        db.query(Submission).delete()
        db.query(Widget).delete()
        db.query(User).delete()
        db.commit()

        print("Creating tenant accounts...")
        tenant_a = User(
            email="tenant_a@example.com",
            hashed_password=get_password_hash("Password123!")
        )
        tenant_b = User(
            email="tenant_b@example.com",
            hashed_password=get_password_hash("Password123!")
        )
        db.add_all([tenant_a, tenant_b])
        db.commit()
        db.refresh(tenant_a)
        db.refresh(tenant_b)

        print("Creating widgets...")
        widget_a = Widget(
            user_id=tenant_a.id,
            title="FlyRank Product Demo Signup",
            description="Subscribe to get early access to our embeddable widget platform.",
            widget_type="signup_form",
            button_text="Get Early Access",
            is_active=True
        )
        widget_a.fields = [
            {"name": "full_name", "label": "Full Name", "type": "text", "required": True},
            {"name": "email", "label": "Email Address", "type": "email", "required": True},
            {"name": "company", "label": "Company Name", "type": "text", "required": False}
        ]

        widget_b = Widget(
            user_id=tenant_b.id,
            title="Tenant B VIP Contact Form",
            description="Contact Tenant B sales team.",
            widget_type="cta",
            button_text="Contact Sales",
            is_active=True
        )
        widget_b.fields = [
            {"name": "email", "label": "Work Email", "type": "email", "required": True}
        ]

        db.add_all([widget_a, widget_b])
        db.commit()
        db.refresh(widget_a)
        db.refresh(widget_b)

        print("Seeding sample submissions for Tenant A...")
        sample_submissions = [
            {
                "data": {"full_name": "Alice Smith", "email": "alice@google.com", "company": "Google"},
                "ip": "8.8.8.8", "country": "United States", "city": "Mountain View", "region": "California", "provider": "ip-api.com"
            },
            {
                "data": {"full_name": "Bob Jones", "email": "bob@bbc.co.uk", "company": "BBC"},
                "ip": "151.101.0.81", "country": "United Kingdom", "city": "London", "region": "England", "provider": "ip-api.com"
            },
            {
                "data": {"full_name": "Charlie Tremblay", "email": "charlie@shopify.com", "company": "Shopify"},
                "ip": "23.227.38.32", "country": "Canada", "city": "Ottawa", "region": "Ontario", "provider": "ipapi.co"
            },
            {
                "data": {"full_name": "David Mueller", "email": "david@sap.de", "company": "SAP"},
                "ip": "194.39.218.20", "country": "Germany", "city": "Walldorf", "region": "Baden-Wurttemberg", "provider": "ip-api.com"
            }
        ]

        for s in sample_submissions:
            sub = Submission(
                widget_id=widget_a.id,
                user_id=tenant_a.id,
                ip_address=s["ip"],
                country=s["country"],
                city=s["city"],
                region=s["region"],
                isp="Demo ISP",
                geo_provider=s["provider"]
            )
            sub.payload = s["data"]
            db.add(sub)
        
        db.commit()

        # Update customer_site/index.html with widget_a.id
        index_html_path = os.path.join(os.path.dirname(__file__), "customer_site", "index.html")
        if os.path.exists(index_html_path):
            with open(index_html_path, "r", encoding="utf-8") as f:
                content = f.read()
            # Replace DEMO_WIDGET_ID or previous widget id with new widget_a.id
            import re
            content = re.sub(r'data-widget-id="[^"]+"', f'data-widget-id="{widget_a.id}"', content)
            with open(index_html_path, "w", encoding="utf-8") as f:
                f.write(content)

        print("\n=======================================================")
        print("SEED COMPLETE SUCCESSFULLY!")
        print("=======================================================")
        print(f"Sample Tenant A Widget ID: {widget_a.id}")
        print(f"Sample Tenant B Widget ID: {widget_b.id}")
        print("Updated customer_site/index.html with Tenant A Widget ID.")
        print("\n--- HOW TO GET OR CREATE WIDGET IDs LIVE ---")
        print("1. Open Swagger UI at http://localhost:8000/docs")
        print("2. Register & Login to get your Bearer Token")
        print("3. Get your Widget IDs:   GET  /api/v1/widgets")
        print("4. Create new Widget:     POST /api/v1/widgets")
        print("=======================================================\n")

    finally:
        db.close()

if __name__ == "__main__":
    seed()
