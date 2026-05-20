from pydantic import BaseModel, ConfigDict, EmailStr
from pydantic import Field, model_validator
from typing import Optional, List
from datetime import datetime
from app.models import TransactionType, TransactionStatus


class UserBase(BaseModel):
    username: str
    email: EmailStr
    full_name: Optional[str] = None


class UserCreate(UserBase):
    password: str = Field(min_length=8)


class UserLogin(BaseModel):
    username: str
    password: str


class UserResponse(UserBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    is_active: bool
    created_at: datetime


class TransactionBase(BaseModel):
    amount: float = Field(gt=0)
    transaction_type: TransactionType
    description: Optional[str] = None
    recipient_account: Optional[str] = None
    sender_account: Optional[str] = None

    @model_validator(mode="after")
    def validate_transfer_accounts(self):
        if self.transaction_type == TransactionType.TRANSFER:
            if not self.sender_account or not self.recipient_account:
                raise ValueError("Transfers require sender_account and recipient_account")
        return self


class TransactionCreate(TransactionBase):
    pass


class TransactionUpdate(BaseModel):
    status: Optional[TransactionStatus] = None
    description: Optional[str] = None


class TransactionResponse(TransactionBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    status: TransactionStatus
    reference_id: str
    created_at: datetime
    updated_at: Optional[datetime] = None


class TransactionLogResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    transaction_id: int
    action: str
    old_status: Optional[str] = None
    new_status: Optional[str] = None
    details: Optional[str] = None
    created_at: datetime


class Token(BaseModel):
    access_token: str
    token_type: str


class TokenData(BaseModel):
    username: Optional[str] = None


class MessageResponse(BaseModel):
    message: str
    success: bool = True


class TransactionSummary(BaseModel):
    total_transactions: int
    total_amount: float
    pending_transactions: int
    completed_transactions: int
    failed_transactions: int
    cancelled_transactions: int
