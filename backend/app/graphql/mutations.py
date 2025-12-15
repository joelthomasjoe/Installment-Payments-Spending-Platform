"""
GraphQL mutations.
"""
import strawberry
from sqlalchemy.orm import Session

from ..database import get_db
from ..services.purchase_service import create_purchase
from ..services.payment_service import process_payment, retry_failed_payment
from .types import (
    CreatePurchaseInput,
    CreatePurchaseResponse,
    ProcessPaymentInput,
    ProcessPaymentResponse,
    RetryPaymentInput,
    RetryPaymentResponse,
    PurchaseType,
    PaymentType,
    InstallmentType
)


def get_db_session() -> Session:
    """Get database session."""
    return next(get_db())


@strawberry.type
class Mutation:
    """GraphQL mutation root."""
    
    @strawberry.mutation
    def create_purchase(self, input: CreatePurchaseInput) -> CreatePurchaseResponse:
        """
        Create a new purchase with installments.
        
        Args:
            input: Purchase creation input
            
        Returns:
            CreatePurchaseResponse with created purchase
        """
        db = get_db_session()
        
        purchase = create_purchase(
            db=db,
            user_id=input.user_id,
            description=input.description,
            total_amount=input.total_amount,
            installment_count=input.installment_count
        )
        
        # Convert installments to GraphQL types
        installments = [
            InstallmentType(
                id=inst.id,
                purchase_id=inst.purchase_id,
                amount=inst.amount,
                due_date=inst.due_date,
                status=inst.status.value,
                sequence_number=inst.sequence_number,
                created_at=inst.created_at
            )
            for inst in purchase.installments
        ]
        
        purchase_type = PurchaseType(
            id=purchase.id,
            user_id=purchase.user_id,
            description=purchase.description,
            total_amount=purchase.total_amount,
            installment_count=purchase.installment_count,
            created_at=purchase.created_at,
            installments=installments
        )
        
        return CreatePurchaseResponse(purchase=purchase_type)
    
    @strawberry.mutation
    def process_payment(self, input: ProcessPaymentInput) -> ProcessPaymentResponse:
        """
        Process a payment for an installment.
        
        This mutation is idempotent - calling it multiple times with the same
        idempotency_key will return the same payment without creating duplicates.
        
        Args:
            input: Payment processing input
            
        Returns:
            ProcessPaymentResponse with payment result
        """
        db = get_db_session()
        
        payment = process_payment(
            db=db,
            installment_id=input.installment_id,
            amount=input.amount,
            idempotency_key=input.idempotency_key
        )
        
        payment_type = PaymentType(
            id=payment.id,
            installment_id=payment.installment_id,
            amount=payment.amount,
            status=payment.status.value,
            idempotency_key=payment.idempotency_key,
            created_at=payment.created_at,
            updated_at=payment.updated_at
        )
        
        return ProcessPaymentResponse(payment=payment_type)
    
    @strawberry.mutation
    def retry_payment(self, input: RetryPaymentInput) -> RetryPaymentResponse:
        """
        Retry a failed payment.
        
        Args:
            input: Retry payment input
            
        Returns:
            RetryPaymentResponse with new payment attempt
        """
        db = get_db_session()
        
        payment = retry_failed_payment(
            db=db,
            payment_id=input.payment_id,
            new_idempotency_key=input.idempotency_key
        )
        
        payment_type = PaymentType(
            id=payment.id,
            installment_id=payment.installment_id,
            amount=payment.amount,
            status=payment.status.value,
            idempotency_key=payment.idempotency_key,
            created_at=payment.created_at,
            updated_at=payment.updated_at
        )
        
        return RetryPaymentResponse(payment=payment_type)

