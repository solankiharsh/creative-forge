"""
Centralized logging configuration for Creative Forge using loguru.

This module provides a consistent logging setup across the entire application.
Import and use the logger instance instead of print statements.

Usage:
    from utils.logger_config import logger
    
    logger.info("Information message")
    logger.debug("Debug message")
    logger.warning("Warning message")
    logger.error("Error message")
    logger.exception("Exception with traceback")
"""

import sys
from pathlib import Path
from loguru import logger

# Remove default handler
logger.remove()

# Add custom handler with format
logger.add(
    sys.stderr,
    format="<green>{time:YYYY-MM-DD HH:mm:ss.SSS}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>",
    level="INFO",
    colorize=True,
)

# Add file handler for persistent logs
log_dir = Path(__file__).parent.parent / "logs"
log_dir.mkdir(exist_ok=True)

logger.add(
    log_dir / "creative_forge_{time:YYYY-MM-DD}.log",
    rotation="00:00",  # Rotate at midnight
    retention="30 days",  # Keep logs for 30 days
    compression="zip",  # Compress old logs
    format="{time:YYYY-MM-DD HH:mm:ss.SSS} | {level: <8} | {name}:{function}:{line} - {message}",
    level="DEBUG",
)

# Export logger instance
__all__ = ["logger"]

