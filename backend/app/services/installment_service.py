"""
Installment calculation service.

Handles the business logic for splitting purchases into installments.
"""
from datetime import datetime, timedelta
from decimal import Decimal
from typing import List
from sqlalchemy.orm import Session
from ..models import Installment, PaymentStatus
from ..utils.errors import InstallmentCalculationError


def calculate_installments(
    total_amount: Decimal,
    installment_count: int,
    purchase_date: datetime,
    frequency_days: int = 30
) -> List[dict]:
    """
    Calculate installment amounts and due dates.
    
    Business rule: All installments are equal amounts.
    Due dates are calculated as purchase_date + (sequence_number * frequency_days).
    
    Args:
        total_amount: Total purchase amount
        installment_count: Number of installments
        purchase_date: Date when purchase was created
        frequency_days: Days between installments (default: 30)
        
    Returns:
        List of dictionaries with 'amount', 'due_date', and 'sequence_number'
        
    Raises:
        InstallmentCalculationError: If calculation fails
    """
    if installment_count <= 0:
        raise InstallmentCalculationError("Installment count must be greater than 0")
    
    if total_amount <= 0:
        raise InstallmentCalculationError("Total amount must be greater than 0")
    
    # Calculate equal installment amount
    # Use Decimal for precise financial calculations
    installment_amount = total_amount / Decimal(installment_count)
    
    # Round to 2 decimal places (cents)
    installment_amount = installment_amount.quantize(Decimal('0.01'))
    
    installments = []
    remainder = total_amount - (installment_amount * installment_count)
    
    # Distribute any remainder to the first installment
    # This ensures the sum equals the total amount exactly
    for i in range(installment_count):
        amount = installment_amount
        if i == 0:
            amount += remainder  # Add remainder to first installment
        
        due_date = purchase_date + timedelta(days=(i + 1) * frequency_days)
        
        installments.append({
            'amount': amount,
            'due_date': due_date,
            'sequence_number': i + 1
        })
    
    return installments


def create_installments_for_purchase(
    db: Session,
    purchase_id: int,
    total_amount: Decimal,
    installment_count: int,
    purchase_date: datetime
) -> List[Installment]:
    """
    Create installment records for a purchase.
    
    Args:
        db: Database session
        purchase_id: ID of the purchase
        total_amount: Total purchase amount
        installment_count: Number of installments
        purchase_date: Date when purchase was created
        
    Returns:
        List of created Installment objects
    """
    installment_data = calculate_installments(total_amount, installment_count, purchase_date)
    
    installments = []
    for data in installment_data:
        installment = Installment(
            purchase_id=purchase_id,
            amount=data['amount'],
            due_date=data['due_date'],
            sequence_number=data['sequence_number'],
            status=PaymentStatus.PENDING
        )
        db.add(installment)
        installments.append(installment)
    
    db.flush()  # Flush to get IDs
    return installments

