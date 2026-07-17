from enum import Enum
from dataclasses import dataclass
from typing import Optional

class PIIType(Enum):
    PERSON = "PERSON"
    EMAIL = "EMAIL"
    PHONE = "PHONE"
    ADDRESS = "ADDRESS"
    COMPANY = "COMPANY"
    DOB = "DOB"
    SSN = "SSN"
    CREDIT_CARD = "CREDIT_CARD"
    IP = "IP"

@dataclass
class PIIEntity:
    """
    Represents a detected Personally Identifiable Information entity.
    """
    text: str
    entity_type: PIIType
    start: int
    end: int
    confidence: Optional[float]
    source: str
    block_index: int
    replacement: Optional[str] = None
