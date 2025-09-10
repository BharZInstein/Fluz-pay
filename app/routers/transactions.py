from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from app.database import get_db
from app.models import User
from app.schemas import (
    TransactionCreate, TransactionUpdate, TransactionResponse, 
    TransactionLogResponse, TransactionSummary, MessageResponse
)
from app.auth import get_current_user
from app.services.transaction_service import TransactionService
from app.logger import log_api_request, log_error

router = APIRouter(prefix="/transactions", tags=["transactions"])


@router.post("/", response_model=TransactionResponse)
def create_transaction(
    transaction_data: TransactionCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Create a new transaction"""
    try:
        if transaction_data.amount <= 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Amount must be greater than 0"
            )
        
        transaction_service = TransactionService(db)
        transaction = transaction_service.create_transaction(current_user.id, transaction_data)
        
        log_api_request("POST", "/transactions/", current_user.id, 201)
        
        return transaction
        
    except HTTPException:
        raise
    except Exception as e:
        log_error(e, "create_transaction")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@router.get("/", response_model=List[TransactionResponse])
def get_transactions(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get user's transactions with pagination"""
    try:
        transaction_service = TransactionService(db)
        transactions = transaction_service.get_user_transactions(
            current_user.id, skip=skip, limit=limit
        )
        
        log_api_request("GET", "/transactions/", current_user.id, 200)
        
        return transactions
        
    except Exception as e:
        log_error(e, "get_transactions")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@router.get("/summary", response_model=TransactionSummary)
def get_transaction_summary(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get transaction summary for the current user"""
    try:
        transaction_service = TransactionService(db)
        summary = transaction_service.get_transaction_summary(current_user.id)
        
        log_api_request("GET", "/transactions/summary", current_user.id, 200)
        
        return summary
        
    except Exception as e:
        log_error(e, "get_transaction_summary")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@router.get("/{transaction_id}", response_model=TransactionResponse)
def get_transaction(
    transaction_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get a specific transaction by ID"""
    try:
        transaction_service = TransactionService(db)
        transaction = transaction_service.get_transaction(transaction_id, current_user.id)
        
        if not transaction:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Transaction not found"
            )
        
        log_api_request("GET", f"/transactions/{transaction_id}", current_user.id, 200)
        
        return transaction
        
    except HTTPException:
        raise
    except Exception as e:
        log_error(e, "get_transaction")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@router.put("/{transaction_id}", response_model=TransactionResponse)
def update_transaction(
    transaction_id: int,
    update_data: TransactionUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update a transaction"""
    try:
        transaction_service = TransactionService(db)
        transaction = transaction_service.update_transaction(
            transaction_id, current_user.id, update_data
        )
        
        if not transaction:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Transaction not found"
            )
        
        log_api_request("PUT", f"/transactions/{transaction_id}", current_user.id, 200)
        
        return transaction
        
    except HTTPException:
        raise
    except Exception as e:
        log_error(e, "update_transaction")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@router.delete("/{transaction_id}", response_model=MessageResponse)
def delete_transaction(
    transaction_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Delete (cancel) a transaction"""
    try:
        transaction_service = TransactionService(db)
        success = transaction_service.delete_transaction(transaction_id, current_user.id)
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Transaction not found"
            )
        
        log_api_request("DELETE", f"/transactions/{transaction_id}", current_user.id, 200)
        
        return MessageResponse(message="Transaction cancelled successfully")
        
    except HTTPException:
        raise
    except Exception as e:
        log_error(e, "delete_transaction")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@router.get("/{transaction_id}/logs", response_model=List[TransactionLogResponse])
def get_transaction_logs(
    transaction_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get logs for a specific transaction"""
    try:
        transaction_service = TransactionService(db)
        logs = transaction_service.get_transaction_logs(transaction_id, current_user.id)
        
        log_api_request("GET", f"/transactions/{transaction_id}/logs", current_user.id, 200)
        
        return logs
        
    except Exception as e:
        log_error(e, "get_transaction_logs")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )
