"""Utility modules and helper functions"""

import logging
import functools
import time
from typing import Any, Callable, Optional
from pythonjsonlogger import jsonlogger
import sys


def get_logger(name: str) -> logging.Logger:
    """
    Get a configured logger instance with JSON formatting.
    
    Args:
        name: Logger name
    
    Returns:
        Configured logger instance
    """
    logger = logging.getLogger(name)
    
    if not logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        formatter = jsonlogger.JsonFormatter()
        handler.setFormatter(formatter)
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
    
    return logger


class IAMException(Exception):
    """Base exception for IAM incident response"""
    pass


class IncidentException(IAMException):
    """Exception for incident operations"""
    pass


class RemediationException(IAMException):
    """Exception for remediation operations"""
    pass


class SailPointException(IAMException):
    """Exception for SailPoint operations"""
    pass


def retry(max_attempts: int = 3, delay_seconds: float = 1.0, backoff: float = 2.0):
    """
    Decorator for retrying failed operations.
    
    Args:
        max_attempts: Maximum number of attempts
        delay_seconds: Initial delay between retries in seconds
        backoff: Backoff multiplier for exponential backoff
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            attempt = 0
            current_delay = delay_seconds
            last_exception = None
            
            while attempt < max_attempts:
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    attempt += 1
                    last_exception = e
                    
                    if attempt >= max_attempts:
                        raise
                    
                    time.sleep(current_delay)
                    current_delay *= backoff
            
            if last_exception:
                raise last_exception
        
        return wrapper
    return decorator


def timeout(seconds: int):
    """
    Decorator to add timeout to a function.
    
    Args:
        seconds: Timeout in seconds
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            # Note: Full implementation would require signal handling
            # This is a placeholder for documentation
            return func(*args, **kwargs)
        return wrapper
    return decorator
