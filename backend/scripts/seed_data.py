"""
Seed script to create initial test data.

Run this script to create a test user and sample data.
"""
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy.orm import Session
from app.database import SessionLocal, engine, Base
from app.models import User, Purchase
from app.services.purchase_service import create_purchase
from decimal import Decimal

# Create tables
Base.metadata.create_all(bind=engine)

def seed_data():
    """Create seed data."""
    db: Session = SessionLocal()
    
    try:
        # Create test user
        user = db.query(User).filter(User.email == "test@example.com").first()
        if not user:
            user = User(
                email="test@example.com",
                name="Test User"
            )
            db.add(user)
            db.commit()
            db.refresh(user)
            print(f"Created user: {user.email} (ID: {user.id})")
        else:
            print(f"User already exists: {user.email} (ID: {user.id})")
        
        # Create sample purchases
        sample_purchases = [
            {
                "description": "Laptop",
                "total_amount": Decimal("1200.00"),
                "installment_count": 6
            },
            {
                "description": "Furniture Set",
                "total_amount": Decimal("800.00"),
                "installment_count": 4
            },
            {
                "description": "Smartphone",
                "total_amount": Decimal("600.00"),
                "installment_count": 3
            }
        ]
        
        for purchase_data in sample_purchases:
            existing = db.query(Purchase).filter(
                Purchase.user_id == user.id,
                Purchase.description == purchase_data["description"]
            ).first()
            
            if not existing:
                purchase = create_purchase(
                    db=db,
                    user_id=user.id,
                    description=purchase_data["description"],
                    total_amount=purchase_data["total_amount"],
                    installment_count=purchase_data["installment_count"]
                )
                print(f"Created purchase: {purchase.description} (ID: {purchase.id})")
            else:
                print(f"Purchase already exists: {existing.description}")
        
        print("\nSeed data created successfully!")
        print(f"\nYou can now use user ID {user.id} in the frontend.")
        
    except Exception as e:
        print(f"Error creating seed data: {e}")
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    seed_data()

