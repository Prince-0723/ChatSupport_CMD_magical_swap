"""
user_db/utils/logger.py — Logging configuration for the Dummy User Database.
"""
import logging
import sys
from user_db.config import LOG_LEVEL

def get_logger(name: str) -> logging.Logger:
    """
    Get a configured logger for the user database module.
    """
    logger = logging.getLogger(name)
    if not logger.handlers:
        logger.setLevel(LOG_LEVEL)
        # Create console handler
        handler = logging.StreamHandler(sys.stdout)
        handler.setLevel(LOG_LEVEL)
        # Format: [timestamp] [level] [logger_name]: message
        formatter = logging.Formatter(
            '[%(asctime)s] [%(levelname)s] [%(name)s]: %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)
        # Prevent propagation to avoid duplicate logging
        logger.propagate = False
    return logger
