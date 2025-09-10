import pytest
from sqlalchemy.orm import Session
from app.services.transaction_service import TransactionService
from app.models import Transaction, TransactionLog, TransactionType, TransactionStatus
from app.schemas import TransactionCreate, TransactionUpdate


def test_create_transaction_success(db_session: Session, test_user):
    """Test successful transaction creation in service"""
    service = TransactionService(db_session)
    transaction_data = TransactionCreate(
        amount=100.0,
        transaction_type=TransactionType.DEBIT,
        description="Test transaction"
    )
    
    transaction = service.create_transaction(test_user.id, transaction_data)
    
    assert transaction is not None
    assert transaction.amount == 100.0
    assert transaction.transaction_type == TransactionType.DEBIT
    assert transaction.user_id == test_user.id
    assert transaction.status == TransactionStatus.PENDING
    assert transaction.reference_id.startswith("TXN_")
    
    # Check that log was created
    logs = db_session.query(TransactionLog).filter(
        TransactionLog.transaction_id == transaction.id
    ).all()
    assert len(logs) == 1
    assert logs[0].action == "created"


def test_get_transaction_success(db_session: Session, test_user, test_transaction):
    """Test getting transaction by ID"""
    service = TransactionService(db_session)
    
    transaction = service.get_transaction(test_transaction.id, test_user.id)
    
    assert transaction is not None
    assert transaction.id == test_transaction.id
    assert transaction.user_id == test_user.id


def test_get_transaction_wrong_user(db_session: Session, test_user2, test_transaction):
    """Test getting transaction with wrong user ID"""
    service = TransactionService(db_session)
    
    transaction = service.get_transaction(test_transaction.id, test_user2.id)
    
    assert transaction is None


def test_get_user_transactions(db_session: Session, test_user):
    """Test getting all transactions for a user"""
    service = TransactionService(db_session)
    
    # Create multiple transactions
    for i in range(3):
        transaction = Transaction(
            user_id=test_user.id,
            amount=100.0 + i * 10,
            transaction_type=TransactionType.DEBIT,
            status=TransactionStatus.PENDING,
            reference_id=f"TXN_TEST{i}"
        )
        db_session.add(transaction)
    db_session.commit()
    
    transactions = service.get_user_transactions(test_user.id)
    
    assert len(transactions) == 3
    assert all(t.user_id == test_user.id for t in transactions)


def test_get_user_transactions_pagination(db_session: Session, test_user):
    """Test pagination in get_user_transactions"""
    service = TransactionService(db_session)
    
    # Create 5 transactions
    for i in range(5):
        transaction = Transaction(
            user_id=test_user.id,
            amount=100.0 + i * 10,
            transaction_type=TransactionType.DEBIT,
            status=TransactionStatus.PENDING,
            reference_id=f"TXN_TEST{i}"
        )
        db_session.add(transaction)
    db_session.commit()
    
    # Test pagination
    transactions = service.get_user_transactions(test_user.id, skip=2, limit=2)
    assert len(transactions) == 2


def test_update_transaction_success(db_session: Session, test_user, test_transaction):
    """Test successful transaction update"""
    service = TransactionService(db_session)
    update_data = TransactionUpdate(
        status=TransactionStatus.COMPLETED,
        description="Updated description"
    )
    
    updated_transaction = service.update_transaction(
        test_transaction.id, test_user.id, update_data
    )
    
    assert updated_transaction is not None
    assert updated_transaction.status == TransactionStatus.COMPLETED
    assert updated_transaction.description == "Updated description"
    
    # Check that log was created
    logs = db_session.query(TransactionLog).filter(
        TransactionLog.transaction_id == test_transaction.id
    ).order_by(TransactionLog.created_at.desc()).all()
    assert len(logs) >= 1
    assert logs[0].action == "updated"


def test_update_transaction_not_found(db_session: Session, test_user):
    """Test updating non-existent transaction"""
    service = TransactionService(db_session)
    update_data = TransactionUpdate(status=TransactionStatus.COMPLETED)
    
    updated_transaction = service.update_transaction(99999, test_user.id, update_data)
    
    assert updated_transaction is None


def test_delete_transaction_success(db_session: Session, test_user, test_transaction):
    """Test successful transaction deletion"""
    service = TransactionService(db_session)
    
    result = service.delete_transaction(test_transaction.id, test_user.id)
    
    assert result is True
    
    # Check that transaction status was changed to cancelled
    db_session.refresh(test_transaction)
    assert test_transaction.status == TransactionStatus.CANCELLED
    
    # Check that log was created
    logs = db_session.query(TransactionLog).filter(
        TransactionLog.transaction_id == test_transaction.id
    ).order_by(TransactionLog.created_at.desc()).all()
    assert len(logs) >= 1
    assert logs[0].action == "cancelled"


def test_delete_transaction_not_found(db_session: Session, test_user):
    """Test deleting non-existent transaction"""
    service = TransactionService(db_session)
    
    result = service.delete_transaction(99999, test_user.id)
    
    assert result is False


def test_get_transaction_summary(db_session: Session, test_user):
    """Test getting transaction summary"""
    service = TransactionService(db_session)
    
    # Create transactions with different statuses
    transactions = [
        Transaction(user_id=test_user.id, amount=100.0, transaction_type=TransactionType.DEBIT, status=TransactionStatus.PENDING, reference_id="TXN1"),
        Transaction(user_id=test_user.id, amount=200.0, transaction_type=TransactionType.CREDIT, status=TransactionStatus.COMPLETED, reference_id="TXN2"),
        Transaction(user_id=test_user.id, amount=150.0, transaction_type=TransactionType.DEBIT, status=TransactionStatus.FAILED, reference_id="TXN3"),
    ]
    
    for transaction in transactions:
        db_session.add(transaction)
    db_session.commit()
    
    summary = service.get_transaction_summary(test_user.id)
    
    assert summary.total_transactions == 3
    assert summary.total_amount == 450.0
    assert summary.pending_transactions == 1
    assert summary.completed_transactions == 1
    assert summary.failed_transactions == 1


def test_get_transaction_logs(db_session: Session, test_user, test_transaction):
    """Test getting transaction logs"""
    service = TransactionService(db_session)
    
    # Create some logs
    log1 = TransactionLog(
        transaction_id=test_transaction.id,
        action="created",
        details="Transaction created"
    )
    log2 = TransactionLog(
        transaction_id=test_transaction.id,
        action="updated",
        details="Status updated",
        old_status="pending",
        new_status="completed"
    )
    
    db_session.add(log1)
    db_session.add(log2)
    db_session.commit()
    
    logs = service.get_transaction_logs(test_transaction.id, test_user.id)
    
    assert len(logs) == 2
    assert logs[0].action == "updated"  # Should be ordered by created_at desc
    assert logs[1].action == "created"


def test_get_transaction_logs_wrong_user(db_session: Session, test_user2, test_transaction):
    """Test getting logs for transaction belonging to different user"""
    service = TransactionService(db_session)
    
    logs = service.get_transaction_logs(test_transaction.id, test_user2.id)
    
    assert len(logs) == 0  # Should return empty list


def test_get_transaction_logs_nonexistent(db_session: Session, test_user):
    """Test getting logs for non-existent transaction"""
    service = TransactionService(db_session)
    
    logs = service.get_transaction_logs(99999, test_user.id)
    
    assert len(logs) == 0  # Should return empty list
