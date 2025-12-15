"""
Purchase service.

Handles purchase creation and business logic.
"""
from decimal import Decimal
from datetime import datetime
from sqlalchemy.orm import Session
from ..models import Purchase, User
from .installment_service import create_installments_for_purchase
import logging

logger = logging.getLogger(__name__)


def create_purchase(
    db: Session,
    user_id: int,
    description: str,
    total_amount: Decimal,
    installment_count: int
) -> Purchase:
    """
    Create a new purchase and its installments.
    
    Args:
        db: Database session
        user_id: ID of the user making the purchase
        description: Description of the purchase
        total_amount: Total purchase amount
        installment_count: Number of installments
        
    Returns:
        Created Purchase object with installments
    """
    # Validate user exists
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise ValueError(f"User {user_id} not found")
    
    # Validate inputs
    if total_amount <= 0:
        raise ValueError("Total amount must be greater than 0")
    
    if installment_count <= 0:
        raise ValueError("Installment count must be greater than 0")
    
    # Create purchase
    purchase_date = datetime.utcnow()
    purchase = Purchase(
        user_id=user_id,
        description=description,
        total_amount=total_amount,
        installment_count=installment_count,
        created_at=purchase_date
    )
    db.add(purchase)
    db.flush()  # Flush to get purchase ID
    
    # Create installments
    create_installments_for_purchase(
        db=db,
        purchase_id=purchase.id,
        total_amount=total_amount,
        installment_count=installment_count,
        purchase_date=purchase_date
    )
    
    db.commit()
    db.refresh(purchase)
    
    logger.info(f"Created purchase {purchase.id} for user {user_id} with {installment_count} installments")
    
    return purchase

