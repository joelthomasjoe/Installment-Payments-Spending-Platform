"""
Tests for installment calculation logic.
"""
import pytest
from decimal import Decimal
from datetime import datetime, timedelta

from app.services.installment_service import (
    calculate_installments,
    create_installments_for_purchase
)
from app.utils.errors import InstallmentCalculationError


def test_calculate_installments_basic():
    """Test basic installment calculation."""
    total = Decimal("1000.00")
    count = 4
    purchase_date = datetime(2024, 1, 1)
    
    installments = calculate_installments(total, count, purchase_date)
    
    assert len(installments) == 4
    assert sum(Decimal(str(i['amount'])) for i in installments) == total
    
    # Check due dates are sequential
    for i, inst in enumerate(installments):
        expected_date = purchase_date + timedelta(days=(i + 1) * 30)
        assert inst['due_date'] == expected_date
        assert inst['sequence_number'] == i + 1


def test_calculate_installments_with_remainder():
    """Test installment calculation with remainder."""
    total = Decimal("1000.00")
    count = 3  # 1000 / 3 = 333.33... (remainder 0.01)
    purchase_date = datetime(2024, 1, 1)
    
    installments = calculate_installments(total, count, purchase_date)
    
    assert len(installments) == 3
    assert sum(Decimal(str(i['amount'])) for i in installments) == total
    
    # First installment should have the remainder
    first_amount = installments[0]['amount']
    other_amounts = [inst['amount'] for inst in installments[1:]]
    
    assert all(amount == other_amounts[0] for amount in other_amounts)
    assert first_amount >= other_amounts[0]


def test_calculate_installments_invalid_count():
    """Test that invalid installment count raises error."""
    with pytest.raises(InstallmentCalculationError):
        calculate_installments(Decimal("1000.00"), 0, datetime(2024, 1, 1))
    
    with pytest.raises(InstallmentCalculationError):
        calculate_installments(Decimal("1000.00"), -1, datetime(2024, 1, 1))


def test_calculate_installments_invalid_amount():
    """Test that invalid amount raises error."""
    with pytest.raises(InstallmentCalculationError):
        calculate_installments(Decimal("0"), 4, datetime(2024, 1, 1))
    
    with pytest.raises(InstallmentCalculationError):
        calculate_installments(Decimal("-100"), 4, datetime(2024, 1, 1))


def test_calculate_installments_custom_frequency():
    """Test installment calculation with custom frequency."""
    total = Decimal("500.00")
    count = 2
    purchase_date = datetime(2024, 1, 1)
    frequency = 15  # 15 days between installments
    
    installments = calculate_installments(total, count, purchase_date, frequency)
    
    assert len(installments) == 2
    assert installments[0]['due_date'] == purchase_date + timedelta(days=15)
    assert installments[1]['due_date'] == purchase_date + timedelta(days=30)


def test_create_installments_for_purchase(db_session, sample_user):
    """Test creating installments in database."""
    from app.models import Purchase
    
    purchase = Purchase(
        user_id=sample_user.id,
        description="Test Purchase",
        total_amount=Decimal("600.00"),
        installment_count=3
    )
    db_session.add(purchase)
    db_session.flush()
    
    installments = create_installments_for_purchase(
        db_session,
        purchase.id,
        Decimal("600.00"),
        3,
        datetime(2024, 1, 1)
    )
    
    assert len(installments) == 3
    assert all(inst.purchase_id == purchase.id for inst in installments)
    assert sum(inst.amount for inst in installments) == Decimal("600.00")

