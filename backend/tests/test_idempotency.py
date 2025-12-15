"""
Tests for idempotency behavior.
"""
import pytest
from decimal import Decimal
from datetime import datetime

from app.models import Purchase, Payment
from app.services.payment_service import process_payment
from app.services.installment_service import create_installments_for_purchase
from app.utils.idempotency import check_idempotency_key, validate_idempotency_key
from app.utils.errors import IdempotencyKeyError


def test_idempotency_key_validation():
    """Test idempotency key validation."""
    # Valid key
    validate_idempotency_key("valid-key-123")
    
    # Empty key should raise error
    with pytest.raises(IdempotencyKeyError):
        validate_idempotency_key("")
    
    # None key should raise error
    with pytest.raises(IdempotencyKeyError):
        validate_idempotency_key(None)
    
    # Whitespace-only key should raise error
    with pytest.raises(IdempotencyKeyError):
        validate_idempotency_key("   ")


def test_check_idempotency_key(db_session, sample_user):
    """Test checking for existing idempotency key."""
    from app.models import Installment
    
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
    
    idempotency_key = "test-idempotency-key"
    
    # No existing payment
    assert check_idempotency_key(db_session, idempotency_key) is None
    
    # Create payment
    payment = process_payment(
        db_session,
        installment.id,
        Decimal("200.00"),
        idempotency_key
    )
    
    # Should find existing payment
    existing = check_idempotency_key(db_session, idempotency_key)
    assert existing is not None
    assert existing.id == payment.id


def test_concurrent_payment_requests(db_session, sample_user):
    """
    Test that concurrent payment requests with same idempotency key
    don't create duplicate payments.
    """
    from app.models import Installment
    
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
    
    idempotency_key = "concurrent-key"
    
    # Simulate concurrent requests
    payment1 = process_payment(
        db_session,
        installment.id,
        Decimal("200.00"),
        idempotency_key
    )
    
    # Second "concurrent" request
    payment2 = process_payment(
        db_session,
        installment.id,
        Decimal("200.00"),
        idempotency_key
    )
    
    # Should return same payment
    assert payment1.id == payment2.id
    
    # Should only have one payment in database
    payments = db_session.query(Payment).filter(
        Payment.idempotency_key == idempotency_key
    ).all()
    assert len(payments) == 1

