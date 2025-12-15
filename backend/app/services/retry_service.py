"""
Retry service for failed payments.

Handles automatic retry logic for failed payments.
"""
from sqlalchemy.orm import Session
from sqlalchemy import and_
from ..models import Payment, Installment, PaymentStatus
from datetime import datetime, timedelta
import logging

logger = logging.getLogger(__name__)


def get_failed_payments_eligible_for_retry(
    db: Session,
    max_retry_age_hours: int = 24
) -> list[Payment]:
    """
    Get failed payments that are eligible for retry.
    
    Criteria:
    - Status is FAILED
    - Payment was created more than max_retry_age_hours ago
    - Installment is still PENDING or FAILED
    
    Args:
        db: Database session
        max_retry_age_hours: Minimum hours before retry is allowed
        
    Returns:
        List of Payment objects eligible for retry
    """
    cutoff_time = datetime.utcnow() - timedelta(hours=max_retry_age_hours)
    
    failed_payments = db.query(Payment).join(Installment).filter(
        and_(
            Payment.status == PaymentStatus.FAILED,
            Payment.created_at < cutoff_time,
            Installment.status.in_([PaymentStatus.PENDING, PaymentStatus.FAILED])
        )
    ).all()
    
    return failed_payments


def schedule_retry_for_failed_payment(
    db: Session,
    payment_id: int,
    idempotency_key: str
) -> Payment:
    """
    Schedule a retry for a failed payment.
    
    This is a wrapper around payment_service.retry_failed_payment
    that can be called by automated retry systems.
    
    Args:
        db: Database session
        payment_id: ID of the failed payment
        idempotency_key: Unique key for the retry attempt
        
    Returns:
        New Payment object with PENDING status
    """
    from .payment_service import retry_failed_payment
    
    logger.info(f"Scheduling retry for failed payment {payment_id}")
    return retry_failed_payment(db, payment_id, idempotency_key)

