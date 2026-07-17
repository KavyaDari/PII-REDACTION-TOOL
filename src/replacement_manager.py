from typing import List, Dict
from faker import Faker
import re

from src.entities import PIIEntity, PIIType
from src.utils import setup_logger

logger = setup_logger(__name__)

class ReplacementManager:
    """
    Responsible for generating and assigning deterministic, realistic fake replacements
    for detected PII entities.
    """
    def __init__(self):
        self.faker = Faker()
        
        # Mappings: original_value -> replacement_value for each PIIType
        self.mappings: Dict[PIIType, Dict[str, str]] = {
            PIIType.PERSON: {},
            PIIType.EMAIL: {},
            PIIType.PHONE: {},
            PIIType.ADDRESS: {},
            PIIType.COMPANY: {},
            PIIType.DOB: {},
            PIIType.IP: {},
            PIIType.CREDIT_CARD: {},
            PIIType.SSN: {}
        }
        
        # To help generate matching emails, we keep a reverse map of original names to fake names
        self.person_name_map: Dict[str, str] = {}
        
    def assign_replacements(self, entities: List[PIIEntity]):
        logger.info("Generating fake identities...")
        
        counts = {p: 0 for p in PIIType}
        
        # Process PERSON entities first to build person_name_map for EMAIL matching
        person_entities = [e for e in entities if e.entity_type == PIIType.PERSON]
        other_entities = [e for e in entities if e.entity_type != PIIType.PERSON]
        
        for e in person_entities + other_entities:
            original = e.text
            t = e.entity_type
            
            if original not in self.mappings[t]:
                replacement = self._generate_replacement(t, original)
                self.mappings[t][original] = replacement
                counts[t] += 1
                
                # If PERSON, save to name map for email matching
                if t == PIIType.PERSON:
                    self.person_name_map[original.lower()] = replacement
            
            e.replacement = self.mappings[t][original]
            
        logger.info(f"Names generated: {counts[PIIType.PERSON]}")
        logger.info(f"Emails generated: {counts[PIIType.EMAIL]}")
        logger.info(f"Companies generated: {counts[PIIType.COMPANY]}")
        logger.info(f"Addresses generated: {counts[PIIType.ADDRESS]}")
        logger.info(f"Phones generated: {counts[PIIType.PHONE]}")
        logger.info("Finished assigning replacements")

    def _generate_replacement(self, entity_type: PIIType, original: str) -> str:
        if entity_type == PIIType.PERSON:
            return self.faker.name()
        elif entity_type == PIIType.EMAIL:
            return self._generate_email(original)
        elif entity_type == PIIType.PHONE:
            return self._generate_phone(original)
        elif entity_type == PIIType.ADDRESS:
            # Faker address often has newlines, replace with commas for single line
            return self.faker.address().replace('\n', ', ')
        elif entity_type == PIIType.COMPANY:
            return self.faker.company()
        elif entity_type == PIIType.DOB:
            return self._generate_dob(original)
        elif entity_type == PIIType.IP:
            return self.faker.ipv4()
        elif entity_type == PIIType.CREDIT_CARD:
            # Generate Luhn valid CC, preserve basic formatting if dashed
            cc = self.faker.credit_card_number()
            if '-' in original and len(cc) >= 16:
                return f"{cc[:4]}-{cc[4:8]}-{cc[8:12]}-{cc[12:]}"
            return cc
        elif entity_type == PIIType.SSN:
            return self.faker.ssn()
        else:
            return "REDACTED"

    def _generate_email(self, original: str) -> str:
        # Check if any part of a known original person's name is in the email
        original_lower = original.lower()
        for orig_name, fake_name in self.person_name_map.items():
            parts = orig_name.split()
            # If a significant part of the original name is in the original email
            if any(len(p) > 2 and p in original_lower for p in parts):
                fake_parts = fake_name.lower().split()
                if len(fake_parts) >= 2:
                    return f"{fake_parts[0]}.{fake_parts[-1]}@example.com"
                return f"{fake_parts[0]}@example.com"
        
        # Fallback to completely random realistic fake email
        return self.faker.email()

    def _generate_phone(self, original: str) -> str:
        # Preserve country code if it exists
        if original.startswith('+'):
            match = re.match(r'^(\+\d{1,3})\s*(.*)', original)
            if match:
                cc = match.group(1)
                fake_num = str(self.faker.random_number(digits=10, fix_len=True))
                # Return in a format preserving the country code
                return f"{cc} {fake_num[:3]}-{fake_num[3:6]}-{fake_num[6:]}"
        # Otherwise fallback to standard faker phone number
        return self.faker.phone_number()

    def _generate_dob(self, original: str) -> str:
        # Generate a fake date in the past (e.g. 18 to 80 years ago)
        fake_date = self.faker.date_of_birth(minimum_age=18, maximum_age=80)
        
        # Preserve common date formats
        if re.match(r'^\d{2}/\d{2}/\d{4}$', original):
            return fake_date.strftime("%m/%d/%Y")
        elif re.match(r'^\d{4}-\d{2}-\d{2}$', original):
            return fake_date.strftime("%Y-%m-%d")
        elif re.match(r'^[A-Za-z]+ \d{1,2}, \d{4}$', original):
            # e.g., March 12, 1995
            return fake_date.strftime("%B %d, %Y")
        elif re.match(r'^\d{1,2} [A-Za-z]+ \d{4}$', original):
            # e.g., 12 March 1995
            return fake_date.strftime("%d %B %Y")
            
        # Default fallback
        return fake_date.strftime("%m/%d/%Y")
