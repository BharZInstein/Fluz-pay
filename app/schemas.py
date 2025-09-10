from pydantic import BaseModel, EmailStr
from typing import Optional, List
from datetime import datetime
from app.models import TransactionType, TransactionStatus


# User Schemas
class UserBase(BaseModel):
    username: str
    email: EmailStr
    full_name: Optional[str] = None


class UserCreate(UserBase):
    password: str


class UserResponse(UserBase):
    id: int
    is_active: str
    created_at: datetime
    
    class Config:
        from_attributes = True


# Transaction Schemas
class TransactionBase(BaseModel):
    amount: float
    transaction_type: TransactionType
    description: Optional[str] = None
    recipient_account: Optional[str] = None
    sender_account: Optional[str] = None


class TransactionCreate(TransactionBase):
    pass


class TransactionUpdate(BaseModel):
    status: Optional[TransactionStatus] = None
    description: Optional[str] = None


class TransactionResponse(TransactionBase):
    id: int
    user_id: int
    status: TransactionStatus
    reference_id: str
    created_at: datetime
    updated_at: Optional[datetime] = None
    
    class Config:
        from_attributes = True


class TransactionLogResponse(BaseModel):
    id: int
    transaction_id: int
    action: str
    old_status: Optional[str] = None
    new_status: Optional[str] = None
    details: Optional[str] = None
    created_at: datetime
    
    class Config:
        from_attributes = True


# Auth Schemas
class Token(BaseModel):
    access_token: str
    token_type: str


class TokenData(BaseModel):
    username: Optional[str] = None


# Response Schemas
class MessageResponse(BaseModel):
    message: str
    success: bool = True


class TransactionSummary(BaseModel):
    total_transactions: int
    total_amount: float
    pending_transactions: int
    completed_transactions: int
    failed_transactions: int
