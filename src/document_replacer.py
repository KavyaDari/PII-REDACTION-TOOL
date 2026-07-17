from typing import List, Dict
import os

from src.doc_parser import DocumentBlock
from src.entities import PIIEntity
from src.utils import setup_logger

logger = setup_logger(__name__)

class DocumentReplacer:
    """
    Replaces detected PII entities in the original document with their assigned fake values.
    Modifies the underlying python-docx objects directly.
    """
    def __init__(self, output_path: str):
        self.output_path = output_path
        
    def replace_entities(self, blocks: List[DocumentBlock], entities: List[PIIEntity], document):
        logger.info("Loading replacement engine...")
        
        # Group entities by block_index
        block_entities: Dict[int, List[PIIEntity]] = {}
        for ent in entities:
            if ent.replacement is not None:
                block_entities.setdefault(ent.block_index, []).append(ent)
                
        blocks_modified = 0
        entities_replaced = 0
        
        logger.info("Replacing Paragraphs...")
        logger.info("Replacing Tables...")
        logger.info("Replacing Headers...")
        logger.info("Replacing Footers...")
        
        for block_idx, block in enumerate(blocks):
            if block_idx in block_entities:
                ents = block_entities[block_idx]
                
                # Sort entities in DESCENDING order by start position to avoid offset shifts
                ents.sort(key=lambda x: x.start, reverse=True)
                
                original_text = block.reference.text
                new_text = original_text
                
                for ent in ents:
                    # Slice replacement to preserve surrounding text perfectly
                    new_text = new_text[:ent.start] + ent.replacement + new_text[ent.end:]
                    entities_replaced += 1
                
                # Modify the docx paragraph object.
                # Note: Setting .text clears all runs, erasing intra-paragraph formatting. 
                # This is acceptable as per project constraints.
                block.reference.text = new_text
                blocks_modified += 1
                
                # Validation: Scan the replacement block to ensure the original text is gone
                for ent in ents:
                    if ent.text in new_text:
                        logger.warning(f"Validation Warning: Original entity '{ent.text}' might still exist in block {block_idx} after replacement.")
                        
        logger.info(f"Blocks Modified: {blocks_modified}")
        logger.info(f"Entities Replaced: {entities_replaced}")
        
        # Ensure output directory exists
        os.makedirs(os.path.dirname(self.output_path), exist_ok=True)
        
        logger.info("Saving redacted document...")
        document.save(self.output_path)
        logger.info("Finished")
