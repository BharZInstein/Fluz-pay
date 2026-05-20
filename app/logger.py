import logging
import sys

import structlog

from app.config import settings

structlog.configure(
    processors=[
        structlog.stdlib.filter_by_level,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
        structlog.processors.UnicodeDecoder(),
        structlog.processors.JSONRenderer()
    ],
    context_class=dict,
    logger_factory=structlog.stdlib.LoggerFactory(),
    wrapper_class=structlog.stdlib.BoundLogger,
    cache_logger_on_first_use=True,
)

logging.basicConfig(
    format="%(message)s",
    filename=settings.log_file,
    stream=None if settings.log_file else sys.stdout,
    level=getattr(logging, settings.log_level.upper()),
)

logger = structlog.get_logger()


def log_transaction_action(transaction_id: int, action: str, details: str = None, 
                          old_status: str = None, new_status: str = None):
    logger.info(
        "Transaction action",
        transaction_id=transaction_id,
        action=action,
        details=details,
        old_status=old_status,
        new_status=new_status
    )


def log_error(error: Exception, context: str = None):
    logger.error(
        "Application error",
        error=str(error),
        error_type=type(error).__name__,
        context=context
    )


def log_api_request(method: str, path: str, user_id: int = None, status_code: int = None):
    logger.info(
        "API request",
        method=method,
        path=path,
        user_id=user_id,
        status_code=status_code
    )
