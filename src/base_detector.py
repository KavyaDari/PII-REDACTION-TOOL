from abc import ABC, abstractmethod
from typing import List

from src.doc_parser import DocumentBlock
from src.entities import PIIEntity

class BaseDetector(ABC):
    """
    Abstract base class for all PII detectors.
    """
    @abstractmethod
    def detect(self, blocks: List[DocumentBlock]) -> List[PIIEntity]:
        """
        Detect PII entities in the given document blocks.
        """
        pass
