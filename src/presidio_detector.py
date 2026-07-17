from typing import List
from presidio_analyzer import AnalyzerEngine
from presidio_analyzer.nlp_engine import NlpEngineProvider

from src.entities import PIIType, PIIEntity
from src.doc_parser import DocumentBlock
from src.base_detector import BaseDetector
from src.utils import setup_logger

logger = setup_logger(__name__)

class PresidioDetector(BaseDetector):
    """
    Detects complex PII entities (such as Addresses, Persons, Companies) 
    using Microsoft Presidio. Acts as a complement to Regex and spaCy.
    """
    def __init__(self):
        logger.info("Loading Presidio Analyzer with en_core_web_sm...")
        configuration = {
            "nlp_engine_name": "spacy",
            "models": [{"lang_code": "en", "model_name": "en_core_web_sm"}],
        }
        provider = NlpEngineProvider(nlp_configuration=configuration)
        nlp_engine = provider.create_engine()

        self.analyzer = AnalyzerEngine(
            nlp_engine=nlp_engine, 
            supported_languages=["en"]
        )
        
        # Map Presidio's internal entity names to our PIIType enum
        self.entity_mapping = {
            "PERSON": PIIType.PERSON,
            "LOCATION": PIIType.ADDRESS,
            "ADDRESS": PIIType.ADDRESS,
            "ORGANIZATION": PIIType.COMPANY,
            "EMAIL_ADDRESS": PIIType.EMAIL,
            "PHONE_NUMBER": PIIType.PHONE,
        }

    def detect(self, blocks: List[DocumentBlock]) -> List[PIIEntity]:
        logger.info("Presidio Detection Started")
        entities: List[PIIEntity] = []
        
        counts = {
            PIIType.ADDRESS: 0,
            PIIType.PERSON: 0,
            PIIType.COMPANY: 0,
            PIIType.EMAIL: 0,
            PIIType.PHONE: 0
        }
        
        for block_index, block in enumerate(blocks):
            text = block.text
            if not text.strip():
                continue
                
            # Analyze text for entities
            results = self.analyzer.analyze(text=text, language='en')
            for res in results:
                if res.entity_type in self.entity_mapping:
                    mapped_type = self.entity_mapping[res.entity_type]
                    matched_text = text[res.start:res.end]
                    
                    entities.append(PIIEntity(
                        text=matched_text,
                        entity_type=mapped_type,
                        start=res.start,
                        end=res.end,
                        confidence=res.score,
                        source="presidio",
                        block_index=block_index
                    ))
                    counts[mapped_type] += 1
                    
        logger.info(f"Addresses Found: {counts[PIIType.ADDRESS]}")
        logger.info(f"Persons Found: {counts[PIIType.PERSON]}")
        logger.info(f"Companies Found: {counts[PIIType.COMPANY]}")
        logger.info(f"Emails Found: {counts[PIIType.EMAIL]}")
        logger.info(f"Phones Found: {counts[PIIType.PHONE]}")
        
        total = sum(counts.values())
        logger.info(f"Total Presidio Entities: {total}")
        
        return entities
