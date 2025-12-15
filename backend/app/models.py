"""
SQLAlchemy database models.

Defines the database schema with proper relationships and constraints.
"""
from sqlalchemy import Column, Integer, String, Numeric, DateTime, ForeignKey, Enum, CheckConstraint, Index
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from datetime import datetime
import enum
from .database import Base


class PaymentStatus(str, enum.Enum):
    """Payment status enumeration with strict state transitions."""
    PENDING = "PENDING"
    PAID = "PAID"
    FAILED = "FAILED"
    RETRY_SCHEDULED = "RETRY_SCHEDULED"


class User(Base):
    """
    User model representing platform users.
    
    Attributes:
        id: Primary key
        email: Unique email address
        name: User's full name
        created_at: Timestamp when user was created
        purchases: Relationship to user's purchases
    """
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    name = Column(String(255), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    # Relationships
    purchases = relationship("Purchase", back_populates="user", cascade="all, delete-orphan")


class Purchase(Base):
    """
    Purchase model representing a purchase transaction.
    
    A purchase is split into multiple installments.
    
    Attributes:
        id: Primary key
        user_id: Foreign key to User
        description: Description of the purchase
        total_amount: Total purchase amount
        installment_count: Number of installments
        created_at: Timestamp when purchase was created
        user: Relationship to User
        installments: Relationship to Installments
    """
    __tablename__ = "purchases"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    description = Column(String(500), nullable=False)
    total_amount = Column(Numeric(10, 2), nullable=False)
    installment_count = Column(Integer, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    # Relationships
    user = relationship("User", back_populates="purchases")
    installments = relationship("Installment", back_populates="purchase", cascade="all, delete-orphan")

    # Constraints
    __table_args__ = (
        CheckConstraint('total_amount > 0', name='check_positive_total_amount'),
        CheckConstraint('installment_count > 0', name='check_positive_installment_count'),
    )


class Installment(Base):
    """
    Installment model representing a single installment of a purchase.
    
    Each installment has a due date and can have multiple payment attempts.
    
    Attributes:
        id: Primary key
        purchase_id: Foreign key to Purchase
        amount: Installment amount (should sum to purchase total)
        due_date: Date when installment is due
        status: Current payment status
        sequence_number: Order of installment (1, 2, 3, ...)
        purchase: Relationship to Purchase
        payments: Relationship to Payment attempts
    """
    __tablename__ = "installments"

    id = Column(Integer, primary_key=True, index=True)
    purchase_id = Column(Integer, ForeignKey("purchases.id", ondelete="CASCADE"), nullable=False, index=True)
    amount = Column(Numeric(10, 2), nullable=False)
    due_date = Column(DateTime(timezone=True), nullable=False, index=True)  # Indexed for upcoming payments query
    status = Column(Enum(PaymentStatus), default=PaymentStatus.PENDING, nullable=False, index=True)
    sequence_number = Column(Integer, nullable=False)  # 1, 2, 3, ...
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    # Relationships
    purchase = relationship("Purchase", back_populates="installments")
    payments = relationship("Payment", back_populates="installment", cascade="all, delete-orphan")

    # Constraints
    __table_args__ = (
        CheckConstraint('amount > 0', name='check_positive_installment_amount'),
        CheckConstraint('sequence_number > 0', name='check_positive_sequence_number'),
        Index('idx_installment_due_date_status', 'due_date', 'status'),  # Composite index for upcoming payments
    )


class Payment(Base):
    """
    Payment model representing a payment attempt.
    
    Supports idempotency through idempotency_key.
    Multiple payment attempts can exist for the same installment.
    
    Attributes:
        id: Primary key
        installment_id: Foreign key to Installment
        amount: Payment amount (must match installment amount)
        status: Payment status (PENDING, PAID, FAILED, RETRY_SCHEDULED)
        idempotency_key: Unique key for idempotent operations
        created_at: Timestamp when payment was created
        updated_at: Timestamp when payment was last updated
        installment: Relationship to Installment
    """
    __tablename__ = "payments"

    id = Column(Integer, primary_key=True, index=True)
    installment_id = Column(Integer, ForeignKey("installments.id", ondelete="CASCADE"), nullable=False, index=True)
    amount = Column(Numeric(10, 2), nullable=False)
    status = Column(Enum(PaymentStatus), default=PaymentStatus.PENDING, nullable=False, index=True)
    idempotency_key = Column(String(255), unique=True, nullable=False, index=True)  # Unique index for idempotency
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False, index=True)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    # Relationships
    installment = relationship("Installment", back_populates="payments")

    # Constraints
    __table_args__ = (
        CheckConstraint('amount > 0', name='check_positive_payment_amount'),
    )

