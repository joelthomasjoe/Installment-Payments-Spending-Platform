"""
GraphQL type definitions using Strawberry.
"""
import strawberry
from datetime import datetime
from decimal import Decimal
from typing import List, Optional
from ..models import PaymentStatus


@strawberry.type
class UserType:
    """GraphQL type for User."""
    id: int
    email: str
    name: str
    created_at: datetime


@strawberry.type
class PurchaseType:
    """GraphQL type for Purchase."""
    id: int
    user_id: int
    description: str
    total_amount: Decimal
    installment_count: int
    created_at: datetime
    installments: List["InstallmentType"] = strawberry.field(default_factory=list)


@strawberry.type
class InstallmentType:
    """GraphQL type for Installment."""
    id: int
    purchase_id: int
    amount: Decimal
    due_date: datetime
    status: str  # PaymentStatus enum as string
    sequence_number: int
    created_at: datetime
    purchase: Optional[PurchaseType] = None
    payments: List["PaymentType"] = strawberry.field(default_factory=list)


@strawberry.type
class PaymentType:
    """GraphQL type for Payment."""
    id: int
    installment_id: int
    amount: Decimal
    status: str  # PaymentStatus enum as string
    idempotency_key: str
    created_at: datetime
    updated_at: datetime
    installment: Optional[InstallmentType] = None


@strawberry.type
class UpcomingPaymentType:
    """GraphQL type for upcoming payment summary."""
    id: int
    amount: Decimal
    due_date: datetime
    status: str
    purchase: PurchaseType


@strawberry.type
class DashboardType:
    """GraphQL type for dashboard summary."""
    total_purchases: int
    total_spent: Decimal
    upcoming_payments: List[UpcomingPaymentType]
    recent_purchases: List[PurchaseType]


# Input types for mutations
@strawberry.input
class CreatePurchaseInput:
    """Input type for creating a purchase."""
    user_id: int
    description: str
    total_amount: Decimal
    installment_count: int


@strawberry.input
class ProcessPaymentInput:
    """Input type for processing a payment."""
    installment_id: int
    amount: Decimal
    idempotency_key: str


@strawberry.input
class RetryPaymentInput:
    """Input type for retrying a failed payment."""
    payment_id: int
    idempotency_key: str


# Response types for mutations
@strawberry.type
class CreatePurchaseResponse:
    """Response type for create purchase mutation."""
    purchase: PurchaseType


@strawberry.type
class ProcessPaymentResponse:
    """Response type for process payment mutation."""
    payment: PaymentType


@strawberry.type
class RetryPaymentResponse:
    """Response type for retry payment mutation."""
    payment: PaymentType

