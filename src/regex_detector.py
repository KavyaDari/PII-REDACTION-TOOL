import re
import ipaddress
from typing import List

from src.entities import PIIType, PIIEntity
from src.doc_parser import DocumentBlock
from src.base_detector import BaseDetector
from src.utils import is_valid_luhn, setup_logger

logger = setup_logger(__name__)

class RegexDetector(BaseDetector):
    """
    Detects PII entities using regular expressions and specific validation logic.
    Identifies Emails, Phone numbers, IPv4 addresses, DOBs, SSNs, and Credit Cards.
    """
    def __init__(self):
        # Email: standard basic pattern (avoiding trailing punctuation)
        self.email_pattern = re.compile(r'[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]*[a-zA-Z0-9]')
        
        # Phone: matches US and international formats
        self.phone_pattern = re.compile(r'(?:\+?\d{1,3}[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}')
        
        # SSN: standard 9-digit SSN format
        self.ssn_pattern = re.compile(r'\b(?!000|666|9\d{2})\d{3}-(?!00)\d{2}-(?!0000)\d{4}\b')
        
        # Credit Card: 13 to 19 digits, possibly with spaces or dashes
        self.cc_pattern = re.compile(r'\b(?:\d[\s-]*){13,19}\b')
        
        # IPv4
        self.ip_pattern = re.compile(r'\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b')
        
        # Date of Birth: formats like MM/DD/YYYY, YYYY-MM-DD
        self.dob_pattern = re.compile(r'\b(?:0?[1-9]|1[0-2])[/-](?:0?[1-9]|[12]\d|3[01])[/-](?:19|20)\d{2}\b|\b(?:19|20)\d{2}[/-](?:0?[1-9]|1[0-2])[/-](?:0?[1-9]|[12]\d|3[01])\b')

    def detect(self, blocks: List[DocumentBlock]) -> List[PIIEntity]:
        logger.info("Regex Detection Started")
        entities: List[PIIEntity] = []
        
        counts = {
            PIIType.EMAIL: 0,
            PIIType.PHONE: 0,
            PIIType.SSN: 0,
            PIIType.CREDIT_CARD: 0,
            PIIType.IP: 0,
            PIIType.DOB: 0
        }

        for block_index, block in enumerate(blocks):
            text = block.text
            
            emails = self._detect_emails(text, block_index)
            entities.extend(emails)
            counts[PIIType.EMAIL] += len(emails)

            phones = self._detect_phones(text, block_index)
            entities.extend(phones)
            counts[PIIType.PHONE] += len(phones)
            
            ssns = self._detect_ssn(text, block_index)
            entities.extend(ssns)
            counts[PIIType.SSN] += len(ssns)
            
            ccs = self._detect_credit_cards(text, block_index)
            entities.extend(ccs)
            counts[PIIType.CREDIT_CARD] += len(ccs)
            
            ips = self._detect_ip_addresses(text, block_index)
            entities.extend(ips)
            counts[PIIType.IP] += len(ips)
            
            dobs = self._detect_dates(text, block_index)
            entities.extend(dobs)
            counts[PIIType.DOB] += len(dobs)

        logger.info(f"Emails Found: {counts[PIIType.EMAIL]}")
        logger.info(f"Phones Found: {counts[PIIType.PHONE]}")
        logger.info(f"Cards Found: {counts[PIIType.CREDIT_CARD]}")
        logger.info(f"IPs Found: {counts[PIIType.IP]}")
        logger.info(f"DOB Found: {counts[PIIType.DOB]}")
        logger.info(f"SSN Found: {counts[PIIType.SSN]}")
        
        total = sum(counts.values())
        logger.info(f"Total Regex Entities: {total}")
        
        return entities

    def _detect_emails(self, text: str, block_index: int) -> List[PIIEntity]:
        entities = []
        for match in self.email_pattern.finditer(text):
            entities.append(PIIEntity(
                text=match.group(),
                entity_type=PIIType.EMAIL,
                start=match.start(),
                end=match.end(),
                confidence=1.0,
                source="regex",
                block_index=block_index
            ))
        return entities

    def _detect_phones(self, text: str, block_index: int) -> List[PIIEntity]:
        entities = []
        for match in self.phone_pattern.finditer(text):
            phone_text = match.group()
            digits = re.sub(r'\D', '', phone_text)
            if 10 <= len(digits) <= 15:
                entities.append(PIIEntity(
                    text=phone_text,
                    entity_type=PIIType.PHONE,
                    start=match.start(),
                    end=match.end(),
                    confidence=0.8,
                    source="regex",
                    block_index=block_index
                ))
        return entities

    def _detect_ssn(self, text: str, block_index: int) -> List[PIIEntity]:
        entities = []
        for match in self.ssn_pattern.finditer(text):
            entities.append(PIIEntity(
                text=match.group(),
                entity_type=PIIType.SSN,
                start=match.start(),
                end=match.end(),
                confidence=1.0,
                source="regex",
                block_index=block_index
            ))
        return entities

    def _detect_credit_cards(self, text: str, block_index: int) -> List[PIIEntity]:
        entities = []
        for match in self.cc_pattern.finditer(text):
            cc_text = match.group()
            # Clean text for Luhn validation
            clean_cc = re.sub(r'[\s-]', '', cc_text)
            if 13 <= len(clean_cc) <= 19 and is_valid_luhn(clean_cc):
                entities.append(PIIEntity(
                    text=cc_text,
                    entity_type=PIIType.CREDIT_CARD,
                    start=match.start(),
                    end=match.end(),
                    confidence=1.0,
                    source="regex",
                    block_index=block_index
                ))
        return entities

    def _detect_ip_addresses(self, text: str, block_index: int) -> List[PIIEntity]:
        entities = []
        for match in self.ip_pattern.finditer(text):
            ip_text = match.group()
            try:
                ipaddress.ip_address(ip_text)
                entities.append(PIIEntity(
                    text=ip_text,
                    entity_type=PIIType.IP,
                    start=match.start(),
                    end=match.end(),
                    confidence=1.0,
                    source="regex",
                    block_index=block_index
                ))
            except ValueError:
                pass
        return entities

    def _detect_dates(self, text: str, block_index: int) -> List[PIIEntity]:
        entities = []
        for match in self.dob_pattern.finditer(text):
            entities.append(PIIEntity(
                text=match.group(),
                entity_type=PIIType.DOB,
                start=match.start(),
                end=match.end(),
                confidence=0.9,
                source="regex",
                block_index=block_index
            ))
        return entities
