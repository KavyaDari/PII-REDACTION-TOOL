"""
Utility functions for the PII Redaction Tool.
Includes logging setup and text validation helpers.
"""

import logging
import sys

def setup_logger(name: str) -> logging.Logger:
    """
    Sets up a structured logger for the application.
    """
    logger = logging.getLogger(name)
    if not logger.hasHandlers():
        logger.setLevel(logging.INFO)
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(formatter)
        logger.addHandler(handler)
    return logger

def is_valid_luhn(card_number: str) -> bool:
    """Validates a credit card number using the Luhn algorithm."""
    digits = [int(c) for c in card_number if c.isdigit()]
    if not digits:
        return False
    checksum = 0
    reverse_digits = digits[::-1]
    for i, digit in enumerate(reverse_digits):
        if i % 2 == 1:
            digit *= 2
            if digit > 9:
                digit -= 9
        checksum += digit
    return checksum % 10 == 0

