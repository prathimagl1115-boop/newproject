"""
Logging Configuration
=====================
Centralized logging for the entire system.
"""

import logging
import sys
from pathlib import Path
from datetime import datetime

sys.path.append(str(Path(__file__).resolve().parent.parent.parent))
from config.settings import LOG_FILE, LOG_LEVEL, LOGS_DIR


def setup_logger(name: str = "TradingSystem", log_file: str = None):
    """
    Setup logger with file and console handlers
    
    Args:
        name: Logger name
        log_file: Log file path (optional)
    
    Returns:
        logging.Logger instance
    """
    # Create logger
    logger = logging.getLogger(name)
    logger.setLevel(getattr(logging, LOG_LEVEL))
    
    # Avoid duplicate handlers
    if logger.handlers:
        return logger
    
    # Create formatters
    detailed_formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(funcName)s:%(lineno)d - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    simple_formatter = logging.Formatter(
        '%(asctime)s - %(levelname)s - %(message)s',
        datefmt='%H:%M:%S'
    )
    
    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(simple_formatter)
    logger.addHandler(console_handler)
    
    # File handler
    if log_file is None:
        log_file = LOG_FILE
    
    file_handler = logging.FileHandler(log_file)
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(detailed_formatter)
    logger.addHandler(file_handler)
    
    return logger


def log_trade(trade_dict: dict, logger: logging.Logger = None):
    """
    Log trade details
    
    Args:
        trade_dict: Dictionary with trade information
        logger: Logger instance (creates new if None)
    """
    if logger is None:
        logger = setup_logger()
    
    logger.info("="*70)
    logger.info("TRADE EXECUTED")
    logger.info("="*70)
    for key, value in trade_dict.items():
        logger.info(f"{key}: {value}")
    logger.info("="*70)


# Create default logger instance
default_logger = setup_logger()