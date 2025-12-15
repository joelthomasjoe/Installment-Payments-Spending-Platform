"""
Idempotency key management utilities.

Ensures that duplicate requests with the same idempotency key
return the same result without creating duplicate payments.
"""
from sqlalchemy.orm import Session
from ..models import Payment
from .errors import IdempotencyKeyError


def check_idempotency_key(db: Session, idempotency_key: str) -> Payment | None:
    """
    Check if a payment with the given idempotency key already exists.
    
    Args:
        db: Database session
        idempotency_key: Unique idempotency key
        
    Returns:
        Existing Payment if found, None otherwise
    """
    return db.query(Payment).filter(Payment.idempotency_key == idempotency_key).first()


def validate_idempotency_key(idempotency_key: str) -> None:
    """
    Validate that idempotency key is not empty.
    
    Args:
        idempotency_key: Idempotency key to validate
        
    Raises:
        IdempotencyKeyError: If key is empty or invalid
    """
    if not idempotency_key or not idempotency_key.strip():
        raise IdempotencyKeyError("Idempotency key cannot be empty")

