"""
Payment processing service.

Handles payment state transitions and business logic.
Enforces strict state transitions: PENDING → PAID, PENDING → FAILED → RETRY_SCHEDULED
"""
from decimal import Decimal
from sqlalchemy.orm import Session
from ..models import Payment, Installment, PaymentStatus
from ..utils.errors import (
    InvalidStateTransitionError,
    PaymentAmountMismatchError
)
from ..utils.idempotency import check_idempotency_key, validate_idempotency_key
import logging

logger = logging.getLogger(__name__)


def validate_payment_amount(payment_amount: Decimal, installment_amount: Decimal) -> None:
    """
    Validate that payment amount matches installment amount.
    
    Args:
        payment_amount: Amount being paid
        installment_amount: Expected installment amount
        
    Raises:
        PaymentAmountMismatchError: If amounts don't match
    """
    if payment_amount != installment_amount:
        raise PaymentAmountMismatchError(
            f"Payment amount {payment_amount} does not match installment amount {installment_amount}"
        )


def validate_state_transition(current_status: PaymentStatus, new_status: PaymentStatus) -> None:
    """
    Validate payment state transition.
    
    Allowed transitions:
    - PENDING → PAID
    - PENDING → FAILED
    - FAILED → RETRY_SCHEDULED
    
    Args:
        current_status: Current payment status
        new_status: Desired new status
        
    Raises:
        InvalidStateTransitionError: If transition is not allowed
    """
    allowed_transitions = {
        PaymentStatus.PENDING: [PaymentStatus.PAID, PaymentStatus.FAILED],
        PaymentStatus.FAILED: [PaymentStatus.RETRY_SCHEDULED],
        PaymentStatus.RETRY_SCHEDULED: [PaymentStatus.PENDING],  # Retry moves back to PENDING
    }
    
    if new_status not in allowed_transitions.get(current_status, []):
        raise InvalidStateTransitionError(
            f"Cannot transition from {current_status.value} to {new_status.value}"
        )


def process_payment(
    db: Session,
    installment_id: int,
    amount: Decimal,
    idempotency_key: str,
    simulate_failure: bool = False
) -> Payment:
    """
    Process a payment for an installment.
    
    This function is idempotent - calling it multiple times with the same
    idempotency_key will return the same payment without creating duplicates.
    
    Args:
        db: Database session
        installment_id: ID of the installment to pay
        amount: Payment amount
        idempotency_key: Unique key for idempotency
        simulate_failure: If True, simulate a payment failure (for testing)
        
    Returns:
        Payment object (existing or newly created)
        
    Raises:
        Various BusinessLogicError exceptions for invalid operations
    """
    # Validate idempotency key
    validate_idempotency_key(idempotency_key)
    
    # Check for existing payment with same idempotency key
    existing_payment = check_idempotency_key(db, idempotency_key)
    if existing_payment:
        logger.info(f"Idempotent payment request: returning existing payment {existing_payment.id}")
        return existing_payment
    
    # Get installment
    installment = db.query(Installment).filter(Installment.id == installment_id).first()
    if not installment:
        raise ValueError(f"Installment {installment_id} not found")
    
    # Validate payment amount
    validate_payment_amount(amount, installment.amount)
    
    # Determine payment status
    if simulate_failure:
        payment_status = PaymentStatus.FAILED
        logger.warning(f"Simulating payment failure for installment {installment_id}")
    else:
        payment_status = PaymentStatus.PAID
        logger.info(f"Processing payment for installment {installment_id}, amount: {amount}")
    
    # Create payment record
    payment = Payment(
        installment_id=installment_id,
        amount=amount,
        status=payment_status,
        idempotency_key=idempotency_key
    )
    db.add(payment)
    
    # Update installment status if payment is successful
    if payment_status == PaymentStatus.PAID:
        # Validate state transition
        validate_state_transition(installment.status, PaymentStatus.PAID)
        installment.status = PaymentStatus.PAID
        logger.info(f"Installment {installment_id} marked as PAID")
    elif payment_status == PaymentStatus.FAILED:
        # Validate state transition
        validate_state_transition(installment.status, PaymentStatus.FAILED)
        installment.status = PaymentStatus.FAILED
        logger.warning(f"Installment {installment_id} marked as FAILED")
    
    db.commit()
    db.refresh(payment)
    
    return payment


def retry_failed_payment(
    db: Session,
    payment_id: int,
    new_idempotency_key: str
) -> Payment:
    """
    Retry a failed payment.
    
    Transitions payment from FAILED to RETRY_SCHEDULED, then creates a new
    payment attempt with PENDING status.
    
    Args:
        db: Database session
        payment_id: ID of the failed payment
        new_idempotency_key: New idempotency key for retry attempt
        
    Returns:
        New Payment object with PENDING status
    """
    # Get original payment
    original_payment = db.query(Payment).filter(Payment.id == payment_id).first()
    if not original_payment:
        raise ValueError(f"Payment {payment_id} not found")
    
    if original_payment.status != PaymentStatus.FAILED:
        raise InvalidStateTransitionError(
            f"Can only retry FAILED payments, current status: {original_payment.status.value}"
        )
    
    # Validate new idempotency key
    validate_idempotency_key(new_idempotency_key)
    
    # Check if retry already exists
    existing_retry = check_idempotency_key(db, new_idempotency_key)
    if existing_retry:
        logger.info(f"Idempotent retry request: returning existing payment {existing_retry.id}")
        return existing_retry
    
    # Update original payment to RETRY_SCHEDULED
    validate_state_transition(original_payment.status, PaymentStatus.RETRY_SCHEDULED)
    original_payment.status = PaymentStatus.RETRY_SCHEDULED
    
    # Create new payment attempt
    new_payment = Payment(
        installment_id=original_payment.installment_id,
        amount=original_payment.amount,
        status=PaymentStatus.PENDING,
        idempotency_key=new_idempotency_key
    )
    db.add(new_payment)
    
    # Update installment status back to PENDING
    installment = db.query(Installment).filter(
        Installment.id == original_payment.installment_id
    ).first()
    if installment:
        installment.status = PaymentStatus.PENDING
    
    logger.info(f"Retry scheduled for payment {payment_id}, new payment ID: {new_payment.id}")
    
    db.commit()
    db.refresh(new_payment)
    
    return new_payment

