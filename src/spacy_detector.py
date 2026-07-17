from typing import List
import spacy
from spacy.cli import download
from spacy.util import is_package

from src.entities import PIIType, PIIEntity
from src.doc_parser import DocumentBlock
from src.base_detector import BaseDetector
from src.config import SPACY_MODEL
from src.utils import setup_logger

logger = setup_logger(__name__)

class SpaCyDetector(BaseDetector):
    """
    Detects PERSON and ORGANIZATION entities using spaCy NER.
    Addresses will be handled by Microsoft Presidio.
    """
    def __init__(self):
        logger.info(f"Loading spaCy model {SPACY_MODEL}...")
        self._ensure_model_installed()
        self.nlp = spacy.load(SPACY_MODEL)
        
    def _ensure_model_installed(self):
        """
        Automatically downloads the required spaCy model if it is not installed.
        """
        if not is_package(SPACY_MODEL):
            logger.info(f"Model '{SPACY_MODEL}' not found. Downloading...")
            download(SPACY_MODEL)
            logger.info(f"'{SPACY_MODEL}' model downloaded successfully.")

    def detect(self, blocks: List[DocumentBlock]) -> List[PIIEntity]:
        logger.info("spaCy Detection Started")
        entities: List[PIIEntity] = []
        
        persons_found = 0
        companies_found = 0
        
        for block_index, block in enumerate(blocks):
            doc = self.nlp(block.text)
            for ent in doc.ents:
                if ent.label_ == "PERSON":
                    entities.append(PIIEntity(
                        text=ent.text,
                        entity_type=PIIType.PERSON,
                        start=ent.start_char,
                        end=ent.end_char,
                        confidence=0.85, # Default spaCy confidence
                        source="spacy",
                        block_index=block_index
                    ))
                    persons_found += 1
                elif ent.label_ == "ORG":
                    entities.append(PIIEntity(
                        text=ent.text,
                        entity_type=PIIType.COMPANY,
                        start=ent.start_char,
                        end=ent.end_char,
                        confidence=0.85,
                        source="spacy",
                        block_index=block_index
                    ))
                    companies_found += 1
                    
        logger.info(f"Persons Found: {persons_found}")
        logger.info(f"Companies Found: {companies_found}")
        logger.info(f"Total spaCy Entities: {persons_found + companies_found}")
        
        return entities
