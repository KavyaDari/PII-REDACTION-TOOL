from typing import List, Dict
from src.entities import PIIEntity, PIIType
from src.utils import setup_logger

logger = setup_logger(__name__)

class EntityMerger:
    """
    Combines entities from multiple detectors, removes duplicates, 
    and resolves overlaps according to predefined priorities.
    """
    def __init__(self):
        # 1 = highest priority, 3 = lowest priority
        self.priority = {
            "regex": 1,
            "presidio": 2,
            "spacy": 3
        }
        self._final_entities: List[PIIEntity] = []

    def merge(self, regex_entities: List[PIIEntity], spacy_entities: List[PIIEntity], presidio_entities: List[PIIEntity]) -> List[PIIEntity]:
        all_entities = regex_entities + spacy_entities + presidio_entities
        
        logger.info(f"Regex Entities: {len(regex_entities)}")
        logger.info(f"SpaCy Entities: {len(spacy_entities)}")
        logger.info(f"Presidio Entities: {len(presidio_entities)}")
        
        # Step 2: Remove Exact Duplicates
        unique_entities = self._remove_exact_duplicates(all_entities)
        duplicates_removed = len(all_entities) - len(unique_entities)
        logger.info(f"Duplicates Removed: {duplicates_removed}")
        
        # Step 3 & 4: Handle Overlapping Entities and Confidence
        resolved_entities = self._resolve_overlaps(unique_entities)
        overlaps_resolved = len(unique_entities) - len(resolved_entities)
        logger.info(f"Overlaps Resolved: {overlaps_resolved}")
        
        # Step 5: Sort final entities by block index and start position
        self._final_entities = sorted(resolved_entities, key=lambda e: (e.block_index, e.start))
        
        logger.info(f"Final Entity Count: {len(self._final_entities)}")
        
        return self._final_entities

    def get_entities_for_block(self, block_index: int) -> List[PIIEntity]:
        """
        Returns all resolved entities for a specific block.
        """
        return [e for e in self._final_entities if e.block_index == block_index]

    def _remove_exact_duplicates(self, entities: List[PIIEntity]) -> List[PIIEntity]:
        """
        Removes exact duplicates (same block, start, end, type).
        Keeps the highest priority/confidence match.
        """
        grouped: Dict[tuple, List[PIIEntity]] = {}
        for e in entities:
            key = (e.block_index, e.start, e.end, e.entity_type)
            grouped.setdefault(key, []).append(e)
            
        unique: List[PIIEntity] = []
        for key, group in grouped.items():
            # Sort by priority, then confidence (descending)
            group.sort(key=lambda x: (
                self.priority.get(x.source, 99),
                -(x.confidence if x.confidence is not None else 0.0)
            ))
            # Keep the best one
            unique.append(group[0])
            
        return unique

    def _resolve_overlaps(self, entities: List[PIIEntity]) -> List[PIIEntity]:
        """
        Resolves overlapping entities using priority, confidence, and length.
        """
        blocks: Dict[int, List[PIIEntity]] = {}
        for e in entities:
            blocks.setdefault(e.block_index, []).append(e)
            
        resolved: List[PIIEntity] = []
        for block_idx, block_entities in blocks.items():
            # Sort by goodness: Priority (asc), Confidence (desc), Length (desc)
            block_entities.sort(key=lambda x: (
                self.priority.get(x.source, 99),
                -(x.confidence if x.confidence is not None else 0.0),
                -(x.end - x.start)
            ))
            
            kept: List[PIIEntity] = []
            for current in block_entities:
                # Check for overlap with already kept entities in this block
                has_overlap = False
                for prev in kept:
                    if max(current.start, prev.start) < min(current.end, prev.end):
                        has_overlap = True
                        break
                
                if not has_overlap:
                    kept.append(current)
                    
            resolved.extend(kept)
            
        return resolved
