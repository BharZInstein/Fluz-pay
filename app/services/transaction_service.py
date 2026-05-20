from sqlalchemy.orm import Session
from sqlalchemy import and_, func
from typing import List, Optional
from datetime import datetime, timezone
import uuid
from app.models import Transaction, TransactionLog, TransactionStatus, TransactionType
from app.schemas import TransactionCreate, TransactionUpdate, TransactionSummary
from app.logger import log_transaction_action, log_error


class TransactionService:
    def __init__(self, db: Session):
        self.db = db

    def create_transaction(self, user_id: int, transaction_data: TransactionCreate) -> Transaction:
        try:
            reference_id = f"TXN_{uuid.uuid4().hex[:12].upper()}"
            transaction = Transaction(
                user_id=user_id,
                amount=transaction_data.amount,
                transaction_type=transaction_data.transaction_type,
                status=TransactionStatus.PENDING,
                description=transaction_data.description,
                reference_id=reference_id,
                recipient_account=transaction_data.recipient_account,
                sender_account=transaction_data.sender_account
            )
            
            self.db.add(transaction)
            self.db.commit()
            self.db.refresh(transaction)
            
            self._log_transaction_action(
                transaction.id, 
                "created", 
                f"Transaction created with amount {transaction_data.amount}"
            )
            
            log_transaction_action(transaction.id, "created", f"Amount: {transaction_data.amount}")
            
            return transaction
            
        except Exception as e:
            self.db.rollback()
            log_error(e, "create_transaction")
            raise

    def get_transaction(self, transaction_id: int, user_id: int) -> Optional[Transaction]:
        try:
            return self.db.query(Transaction).filter(
                and_(Transaction.id == transaction_id, Transaction.user_id == user_id)
            ).first()
        except Exception as e:
            log_error(e, "get_transaction")
            raise

    def get_user_transactions(
        self,
        user_id: int,
        skip: int = 0,
        limit: int = 100,
        status: Optional[TransactionStatus] = None,
        transaction_type: Optional[TransactionType] = None,
        min_amount: Optional[float] = None,
        max_amount: Optional[float] = None,
    ) -> List[Transaction]:
        try:
            query = self.db.query(Transaction).filter(Transaction.user_id == user_id)
            if status is not None:
                query = query.filter(Transaction.status == status)
            if transaction_type is not None:
                query = query.filter(Transaction.transaction_type == transaction_type)
            if min_amount is not None:
                query = query.filter(Transaction.amount >= min_amount)
            if max_amount is not None:
                query = query.filter(Transaction.amount <= max_amount)

            return query.order_by(Transaction.created_at.desc()).offset(skip).limit(limit).all()
        except Exception as e:
            log_error(e, "get_user_transactions")
            raise

    def update_transaction(self, transaction_id: int, user_id: int, 
                          update_data: TransactionUpdate) -> Optional[Transaction]:
        try:
            transaction = self.get_transaction(transaction_id, user_id)
            if not transaction:
                return None
            
            old_status = transaction.status
            
            if update_data.status is not None:
                transaction.status = update_data.status
            if update_data.description is not None:
                transaction.description = update_data.description
            
            transaction.updated_at = datetime.now(timezone.utc)
            
            self.db.commit()
            self.db.refresh(transaction)
            
            self._log_transaction_action(
                transaction.id,
                "updated",
                f"Status changed from {old_status} to {transaction.status}",
                old_status=old_status.value,
                new_status=transaction.status.value
            )
            
            log_transaction_action(
                transaction.id, 
                "updated", 
                f"Status: {old_status.value} -> {transaction.status.value}"
            )
            
            return transaction
            
        except Exception as e:
            self.db.rollback()
            log_error(e, "update_transaction")
            raise

    def delete_transaction(self, transaction_id: int, user_id: int) -> bool:
        try:
            transaction = self.get_transaction(transaction_id, user_id)
            if not transaction:
                return False
            
            old_status = transaction.status
            transaction.status = TransactionStatus.CANCELLED
            transaction.updated_at = datetime.now(timezone.utc)
            
            self.db.commit()
            
            self._log_transaction_action(
                transaction.id,
                "cancelled",
                "Transaction cancelled",
                old_status=old_status.value,
                new_status=TransactionStatus.CANCELLED.value
            )
            
            log_transaction_action(transaction.id, "cancelled")
            
            return True
            
        except Exception as e:
            self.db.rollback()
            log_error(e, "delete_transaction")
            raise

    def get_transaction_summary(self, user_id: int) -> TransactionSummary:
        try:
            total_stats = self.db.query(
                func.count(Transaction.id).label('total_count'),
                func.sum(Transaction.amount).label('total_amount')
            ).filter(Transaction.user_id == user_id).first()
            
            status_counts = self.db.query(
                Transaction.status,
                func.count(Transaction.id).label('count')
            ).filter(Transaction.user_id == user_id).group_by(Transaction.status).all()
            
            status_dict = {status: count for status, count in status_counts}
            
            return TransactionSummary(
                total_transactions=total_stats.total_count or 0,
                total_amount=float(total_stats.total_amount or 0),
                pending_transactions=status_dict.get(TransactionStatus.PENDING, 0),
                completed_transactions=status_dict.get(TransactionStatus.COMPLETED, 0),
                failed_transactions=status_dict.get(TransactionStatus.FAILED, 0),
                cancelled_transactions=status_dict.get(TransactionStatus.CANCELLED, 0)
            )
            
        except Exception as e:
            log_error(e, "get_transaction_summary")
            raise

    def _log_transaction_action(self, transaction_id: int, action: str, 
                               details: str = None, old_status: str = None, 
                               new_status: str = None):
        try:
            log_entry = TransactionLog(
                transaction_id=transaction_id,
                action=action,
                old_status=old_status,
                new_status=new_status,
                details=details
            )
            self.db.add(log_entry)
            self.db.commit()
        except Exception as e:
            log_error(e, "_log_transaction_action")

    def get_transaction_logs(self, transaction_id: int, user_id: int) -> List[TransactionLog]:
        try:
            transaction = self.get_transaction(transaction_id, user_id)
            if not transaction:
                return []
            
            return self.db.query(TransactionLog).filter(
                TransactionLog.transaction_id == transaction_id
            ).order_by(
                TransactionLog.created_at.desc(),
                TransactionLog.id.desc(),
            ).all()
            
        except Exception as e:
            log_error(e, "get_transaction_logs")
            raise
