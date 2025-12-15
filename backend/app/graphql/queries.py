"""
GraphQL queries.
"""
import strawberry
from typing import List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import and_, func
from datetime import datetime
from decimal import Decimal

from ..database import get_db
from ..models import User, Purchase, Installment, Payment, PaymentStatus
from .types import (
    UserType,
    PurchaseType,
    InstallmentType,
    PaymentType,
    DashboardType,
    UpcomingPaymentType
)


def get_db_session() -> Session:
    """Get database session."""
    return next(get_db())


@strawberry.type
class Query:
    """GraphQL query root."""
    
    @strawberry.field
    def user(self, id: int) -> Optional[UserType]:
        """Get a user by ID."""
        db = get_db_session()
        user = db.query(User).filter(User.id == id).first()
        if not user:
            return None
        return UserType(
            id=user.id,
            email=user.email,
            name=user.name,
            created_at=user.created_at
        )
    
    @strawberry.field
    def users(self) -> List[UserType]:
        """Get all users."""
        db = get_db_session()
        users = db.query(User).all()
        return [
            UserType(
                id=user.id,
                email=user.email,
                name=user.name,
                created_at=user.created_at
            )
            for user in users
        ]
    
    @strawberry.field
    def purchase(self, id: int) -> Optional[PurchaseType]:
        """Get a purchase by ID."""
        db = get_db_session()
        purchase = db.query(Purchase).filter(Purchase.id == id).first()
        if not purchase:
            return None
        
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
        
        return PurchaseType(
            id=purchase.id,
            user_id=purchase.user_id,
            description=purchase.description,
            total_amount=purchase.total_amount,
            installment_count=purchase.installment_count,
            created_at=purchase.created_at,
            installments=installments
        )
    
    @strawberry.field
    def purchases(self, userId: Optional[int] = None) -> List[PurchaseType]:
        """Get purchases, optionally filtered by userId."""
        db = get_db_session()
        query = db.query(Purchase)
        
        if userId:
            query = query.filter(Purchase.user_id == userId)
        
        purchases = query.order_by(Purchase.created_at.desc()).all()
        
        result = []
        for purchase in purchases:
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
            
            result.append(PurchaseType(
                id=purchase.id,
                user_id=purchase.user_id,
                description=purchase.description,
                total_amount=purchase.total_amount,
                installment_count=purchase.installment_count,
                created_at=purchase.created_at,
                installments=installments
            ))
        
        return result
    
    @strawberry.field
    def payments(self, userId: Optional[int] = None) -> List[PaymentType]:
        """Get payment history, optionally filtered by userId."""
        db = get_db_session()
        query = db.query(Payment).join(Installment).join(Purchase)
        
        if userId:
            query = query.filter(Purchase.user_id == userId)
        
        payments = query.order_by(Payment.created_at.desc()).all()
        
        return [
            PaymentType(
                id=payment.id,
                installment_id=payment.installment_id,
                amount=payment.amount,
                status=payment.status.value,
                idempotency_key=payment.idempotency_key,
                created_at=payment.created_at,
                updated_at=payment.updated_at
            )
            for payment in payments
        ]
    
    @strawberry.field
    def dashboard(self, userId: int) -> DashboardType:
        """Get dashboard data for a user."""
        db = get_db_session()
        
        # Get user's purchases
        purchases = db.query(Purchase).filter(Purchase.user_id == userId).all()
        
        # Calculate totals
        total_purchases = len(purchases)
        total_spent = sum(p.total_amount for p in purchases)
        
        # Get upcoming payments (PENDING installments with due_date in future)
        now = datetime.utcnow()
        upcoming_installments = db.query(Installment).join(Purchase).filter(
            and_(
                Purchase.user_id == userId,
                Installment.status == PaymentStatus.PENDING,
                Installment.due_date >= now
            )
        ).order_by(Installment.due_date.asc()).limit(10).all()
        
        upcoming_payments = []
        for inst in upcoming_installments:
            purchase = inst.purchase
            purchase_type = PurchaseType(
                id=purchase.id,
                user_id=purchase.user_id,
                description=purchase.description,
                total_amount=purchase.total_amount,
                installment_count=purchase.installment_count,
                created_at=purchase.created_at,
                installments=[]  # Don't include nested installments
            )
            
            upcoming_payments.append(UpcomingPaymentType(
                id=inst.id,
                amount=inst.amount,
                due_date=inst.due_date,
                status=inst.status.value,
                purchase=purchase_type
            ))
        
        # Get recent purchases
        recent_purchases = [
            PurchaseType(
                id=p.id,
                user_id=p.user_id,
                description=p.description,
                total_amount=p.total_amount,
                installment_count=p.installment_count,
                created_at=p.created_at,
                installments=[]  # Don't include nested installments for list view
            )
            for p in purchases[:10]
        ]
        
        return DashboardType(
            total_purchases=total_purchases,
            total_spent=Decimal(str(total_spent)),
            upcoming_payments=upcoming_payments,
            recent_purchases=recent_purchases
        )

