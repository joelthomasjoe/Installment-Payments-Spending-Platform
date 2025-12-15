"""
Custom error classes for the application.
"""
from typing import Optional


class BusinessLogicError(Exception):
    """Base exception for business logic errors."""
    def __init__(self, message: str, code: Optional[str] = None):
        self.message = message
        self.code = code
        super().__init__(self.message)


class InvalidStateTransitionError(BusinessLogicError):
    """Raised when an invalid state transition is attempted."""
    def __init__(self, message: str):
        super().__init__(message, code="INVALID_STATE_TRANSITION")


class IdempotencyKeyError(BusinessLogicError):
    """Raised when idempotency key validation fails."""
    def __init__(self, message: str):
        super().__init__(message, code="IDEMPOTENCY_KEY_ERROR")


class PaymentAmountMismatchError(BusinessLogicError):
    """Raised when payment amount doesn't match installment amount."""
    def __init__(self, message: str):
        super().__init__(message, code="PAYMENT_AMOUNT_MISMATCH")


class InstallmentCalculationError(BusinessLogicError):
    """Raised when installment calculation fails."""
    def __init__(self, message: str):
        super().__init__(message, code="INSTALLMENT_CALCULATION_ERROR")

