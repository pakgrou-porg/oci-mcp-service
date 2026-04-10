"""Structured JSON Logging with Correlation IDs for MCP Service."""

import logging
import json
import uuid
import sys
from datetime import datetime, timezone
from contextvars import ContextVar
from typing import Any, Dict, Optional

# =============================================================================
# Context Variables
# =============================================================================

# Correlation ID for request tracing across services
correlation_id_ctx: ContextVar[str] = ContextVar('correlation_id', default='')

# User identity from mTLS cert
user_identity_ctx: ContextVar[Optional[str]] = ContextVar('user_identity', default=None)

# Request ID for fine-grained tracing
request_id_ctx: ContextVar[str] = ContextVar('request_id', default='')


# =============================================================================
# Structured JSON Formatter
# =============================================================================

class StructuredJsonFormatter(logging.Formatter):
    """Format log records as structured JSON with correlation IDs."""
    
    # OCI service names for structured logging
    SERVICE_NAME = 'oci-mcp-service'
    
    @staticmethod
    def _generate_short_id() -> str:
        """Generate a short unique ID (8 chars)."""
        return str(uuid.uuid4())[:8]
    
    def format(self, record: logging.LogRecord) -> str:
        """Format log record as JSON string."""
        log_entry: Dict[str, Any] = {
            'timestamp': datetime.now(timezone.utc).isoformat(),
            'level': record.levelname,
            'logger': record.name,
            'message': record.getMessage(),
            'correlation_id': correlation_id_ctx.get() or self._generate_short_id(),
            'request_id': request_id_ctx.get() or self._generate_short_id(),
            'user_identity': user_identity_ctx.get(),
            'service': self.SERVICE_NAME,
            'module': record.module,
            'function': record.funcName,
            'line': record.lineno,
        }
        
        # Add exception info if present
        if record.exc_info:
            log_entry['exception'] = {
                'type': type(record.exc_info[1]).__name__ if record.exc_info[1] else 'Unknown',
                'message': str(record.exc_info[1]) if record.exc_info[1] else 'No message',
                'traceback': self.formatException(record.exc_info)
            }
        
        # Add custom extra data if present
        if hasattr(record, 'extra_data'):
            extra = getattr(record, 'extra_data')
            if isinstance(extra, dict):
                # Merge extra data, avoiding overwriting core fields
                for key, value in extra.items():
                    if key not in log_entry:
                        log_entry[key] = value
        
        # Add process/thread info for debugging
        log_entry['process'] = record.process
        log_entry['thread'] = record.thread
        
        return json.dumps(log_entry, default=str)


# =============================================================================
# Utility Functions
# =============================================================================

def _generate_short_id() -> str:
    """Generate a short unique ID (8 chars)."""
    return str(uuid.uuid4())[:8]


def get_correlation_id() -> str:
    """Get current correlation ID or generate new one."""
    cid = correlation_id_ctx.get()
    if not cid:
        cid = _generate_short_id()
        set_correlation_id(cid)
    return cid


def set_correlation_id(correlation_id: str) -> None:
    """Set correlation ID for current context."""
    correlation_id_ctx.set(correlation_id)


def get_request_id() -> str:
    """Get current request ID or generate new one."""
    rid = request_id_ctx.get()
    if not rid:
        rid = _generate_short_id()
        set_request_id(rid)
    return rid


def set_request_id(request_id: str) -> None:
    """Set request ID for current context."""
    request_id_ctx.set(request_id)


def get_user_identity() -> Optional[str]:
    """Get user identity from mTLS context."""
    return user_identity_ctx.get()


def set_user_identity(user_identity: Optional[str]) -> None:
    """Set user identity from mTLS cert."""
    user_identity_ctx.set(user_identity)


def reset_context() -> None:
    """Reset all context variables for new request."""
    new_correlation_id = _generate_short_id()
    new_request_id = _generate_short_id()
    correlation_id_ctx.set(new_correlation_id)
    request_id_ctx.set(new_request_id)
    # user_identity typically preserved across requests from same client


# =============================================================================
# Logger Configuration
# =============================================================================

def configure_logging(level: int = logging.INFO, json_format: bool = True) -> logging.Logger:
    """Configure root logger with structured JSON formatting.
    
    Args:
        level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        json_format: If True, use JSON format. If False, use human-readable format.
    
    Returns:
        Configured root logger
    """
    root_logger = logging.getLogger()
    root_logger.setLevel(level)
    
    # Remove existing handlers
    root_logger.handlers.clear()
    
    # Create console handler
    handler = logging.StreamHandler(sys.stdout)
    handler.setLevel(level)
    
    # Set formatter
    if json_format:
        formatter = StructuredJsonFormatter()
    else:
        formatter = logging.Formatter(
            '%(asctime)s [%(levelname)s] %(name)s: %(message)s '
            '(correlation_id=%(correlation_id)s, request_id=%(request_id)s)',
            datefmt='%Y-%m-%dT%H:%M:%S%z'
        )
    
    handler.setFormatter(formatter)
    root_logger.addHandler(handler)
    
    # Set third-party loggers to WARNING to reduce noise
    logging.getLogger('oci').setLevel(logging.WARNING)
    logging.getLogger('httpx').setLevel(logging.WARNING)
    logging.getLogger('httpcore').setLevel(logging.WARNING)
    logging.getLogger('prometheus_client').setLevel(logging.WARNING)
    
    return root_logger


def get_logger(name: str) -> logging.Logger:
    """Get a logger with the given name.
    
    Args:
        name: Logger name (typically __name__)
    
    Returns:
        Logger instance
    """
    return logging.getLogger(name)


class AuditLogger:
    """Specialized logger for audit events with hash chain verification."""
    
    def __init__(self, logger_name: str = 'oci.audit'):
        self.logger = logging.getLogger(logger_name)
        self.logger.setLevel(logging.INFO)
        self._prev_hash = '0' * 64  # Genesis hash
    
    def log_audit_event(
        self,
        action: str,
        user: str,
        resource: str,
        details: Dict[str, Any],
        confirm: bool = False
    ) -> str:
        """Log an audit event with hash chain.
        
        Returns:
            The hash of this log entry for chain verification
        """
        import hashlib
        
        entry = {
            'timestamp': datetime.now(timezone.utc).isoformat(),
            'action': action,
            'user': user,
            'resource': resource,
            'details': details,
            'confirm': confirm,
            'prev_hash': self._prev_hash,
        }
        
        # Calculate hash of this entry
        entry_hash = hashlib.sha256(
            json.dumps(entry, sort_keys=True).encode()
        ).hexdigest()
        entry['hash'] = entry_hash
        
        # Update prev_hash for next entry
        self._prev_hash = entry_hash
        
        # Log the entry
        self.logger.info(
            json.dumps(entry),
            extra={'extra_data': {'event_type': 'audit'}}
        )
        
        return entry_hash
    
    def verify_chain(self, entries: list) -> bool:
        """Verify integrity of audit log chain.
        
        Args:
            entries: List of audit log entries (ordered by timestamp)
        
        Returns:
            True if chain is intact, False if tampering detected
        """
        import hashlib
        
        prev_hash = '0' * 64
        for entry in entries:
            # Verify prev_hash matches
            if entry.get('prev_hash') != prev_hash:
                return False
            
            # Recalculate hash and verify
            entry_copy = entry.copy()
            stored_hash = entry_copy.pop('hash', None)
            if not stored_hash:
                return False
            
            calculated_hash = hashlib.sha256(
                json.dumps(entry_copy, sort_keys=True).encode()
            ).hexdigest()
            
            if calculated_hash != stored_hash:
                return False
            
            prev_hash = stored_hash
        
        return True
