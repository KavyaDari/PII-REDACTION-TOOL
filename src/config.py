"""
Configuration constants and settings for the PII Redaction Tool.
"""

import os

# Base Directories
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INPUT_DIR = os.path.join(BASE_DIR, "input")
OUTPUT_DIR = os.path.join(BASE_DIR, "output")
EVAL_DIR = os.path.join(BASE_DIR, "evaluation")

# Default Models
SPACY_MODEL = "en_core_web_sm"

# PII Types
PII_TYPES = [
    "PERSON",
    "EMAIL",
    "PHONE",
    "COMPANY",
    "ADDRESS",
    "DOB",
    "CREDIT_CARD",
    "SSN",
    "IP"
]
