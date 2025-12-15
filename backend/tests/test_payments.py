"""
Tests for payment processing and state transitions.
"""
import pytest
from decimal import Decimal
from datetime import datetime, timedelta

from app.models import Purchase, Installment, Payment, PaymentStatus
from app.services.payment_service import (
    process_payment,
    retry_failed_payment,
    validate_state_transition
)
from app.services.installment_service import create_installments_for_purchase
from app.utils.errors import (
    InvalidStateTransitionError,
    PaymentAmountMismatchError
)


def test_process_payment_success(db_session, sample_user):
    """Test successful payment processing."""
    # Create purchase and installment
    purchase = Purchase(
        user_id=sample_user.id,
        description="Test Purchase",
        total_amount=Decimal("200.00"),
        installment_count=1
    )
    db_session.add(purchase)
    db_session.flush()
    
    create_installments_for_purchase(
        db_session, purchase.id, Decimal("200.00"), 1, datetime.utcnow()
    )
    
    installment = db_session.query(Installment).filter(
        Installment.purchase_id == purchase.id
    ).first()
    
    # Process payment
    payment = process_payment(
        db_session,
        installment.id,
        Decimal("200.00"),
        "test-key-1"
    )
    
    assert payment.status == PaymentStatus.PAID
    assert payment.amount == Decimal("200.00")
    assert payment.idempotency_key == "test-key-1"
    
    # Check installment status updated
    db_session.refresh(installment)
    assert installment.status == PaymentStatus.PAID


def test_process_payment_idempotency(db_session, sample_user):
    """Test that duplicate idempotency keys return same payment."""
    # Create purchase and installment
    purchase = Purchase(
        user_id=sample_user.id,
        description="Test Purchase",
        total_amount=Decimal("200.00"),
        installment_count=1
    )
    db_session.add(purchase)
    db_session.flush()
    
    create_installments_for_purchase(
        db_session, purchase.id, Decimal("200.00"), 1, datetime.utcnow()
    )
    
    installment = db_session.query(Installment).filter(
        Installment.purchase_id == purchase.id
    ).first()
    
    idempotency_key = "duplicate-key-123"
    
    # First payment
    payment1 = process_payment(
        db_session,
        installment.id,
        Decimal("200.00"),
        idempotency_key
    )
    
    # Second payment with same key
    payment2 = process_payment(
        db_session,
        installment.id,
        Decimal("200.00"),
        idempotency_key
    )
    
    assert payment1.id == payment2.id
    assert payment1.idempotency_key == payment2.idempotency_key


def test_process_payment_amount_mismatch(db_session, sample_user):
    """Test that payment amount mismatch raises error."""
    purchase = Purchase(
        user_id=sample_user.id,
        description="Test Purchase",
        total_amount=Decimal("200.00"),
        installment_count=1
    )
    db_session.add(purchase)
    db_session.flush()
    
    create_installments_for_purchase(
        db_session, purchase.id, Decimal("200.00"), 1, datetime.utcnow()
    )
    
    installment = db_session.query(Installment).filter(
        Installment.purchase_id == purchase.id
    ).first()
    
    with pytest.raises(PaymentAmountMismatchError):
        process_payment(
            db_session,
            installment.id,
            Decimal("150.00"),  # Wrong amount
            "test-key-2"
        )


def test_process_payment_failure(db_session, sample_user):
    """Test payment failure simulation."""
    purchase = Purchase(
        user_id=sample_user.id,
        description="Test Purchase",
        total_amount=Decimal("200.00"),
        installment_count=1
    )
    db_session.add(purchase)
    db_session.flush()
    
    create_installments_for_purchase(
        db_session, purchase.id, Decimal("200.00"), 1, datetime.utcnow()
    )
    
    installment = db_session.query(Installment).filter(
        Installment.purchase_id == purchase.id
    ).first()
    
    # Simulate failure
    payment = process_payment(
        db_session,
        installment.id,
        Decimal("200.00"),
        "test-key-3",
        simulate_failure=True
    )
    
    assert payment.status == PaymentStatus.FAILED
    db_session.refresh(installment)
    assert installment.status == PaymentStatus.FAILED


def test_retry_failed_payment(db_session, sample_user):
    """Test retrying a failed payment."""
    purchase = Purchase(
        user_id=sample_user.id,
        description="Test Purchase",
        total_amount=Decimal("200.00"),
        installment_count=1
    )
    db_session.add(purchase)
    db_session.flush()
    
    create_installments_for_purchase(
        db_session, purchase.id, Decimal("200.00"), 1, datetime.utcnow()
    )
    
    installment = db_session.query(Installment).filter(
        Installment.purchase_id == purchase.id
    ).first()
    
    # Create failed payment
    failed_payment = process_payment(
        db_session,
        installment.id,
        Decimal("200.00"),
        "failed-key-1",
        simulate_failure=True
    )
    
    # Retry payment
    retry_payment = retry_failed_payment(
        db_session,
        failed_payment.id,
        "retry-key-1"
    )
    
    assert retry_payment.status == PaymentStatus.PENDING
    assert retry_payment.idempotency_key == "retry-key-1"
    
    # Original payment should be RETRY_SCHEDULED
    db_session.refresh(failed_payment)
    assert failed_payment.status == PaymentStatus.RETRY_SCHEDULED
    
    # Installment should be back to PENDING
    db_session.refresh(installment)
    assert installment.status == PaymentStatus.PENDING


def test_validate_state_transition_valid():
    """Test valid state transitions."""
    # PENDING -> PAID
    validate_state_transition(PaymentStatus.PENDING, PaymentStatus.PAID)
    
    # PENDING -> FAILED
    validate_state_transition(PaymentStatus.PENDING, PaymentStatus.FAILED)
    
    # FAILED -> RETRY_SCHEDULED
    validate_state_transition(PaymentStatus.FAILED, PaymentStatus.RETRY_SCHEDULED)


def test_validate_state_transition_invalid():
    """Test invalid state transitions raise error."""
    # PAID -> FAILED (not allowed)
    with pytest.raises(InvalidStateTransitionError):
        validate_state_transition(PaymentStatus.PAID, PaymentStatus.FAILED)
    
    # PAID -> PENDING (not allowed)
    with pytest.raises(InvalidStateTransitionError):
        validate_state_transition(PaymentStatus.PAID, PaymentStatus.PENDING)
    
    # FAILED -> PAID (not allowed directly)
    with pytest.raises(InvalidStateTransitionError):
        validate_state_transition(PaymentStatus.FAILED, PaymentStatus.PAID)

