"""
Main entry point for the PII Redaction Tool.
"""

import argparse
import os
import sys

from src.config import INPUT_DIR, OUTPUT_DIR
from src.utils import setup_logger
from src.doc_parser import DocumentParser
from src.regex_detector import RegexDetector
from src.spacy_detector import SpaCyDetector
from src.presidio_detector import PresidioDetector
from src.entity_merger import EntityMerger
from src.replacement_manager import ReplacementManager
from src.document_replacer import DocumentReplacer
from src.evaluator import PIIEvaluator

logger = setup_logger(__name__)

def parse_args():
    parser = argparse.ArgumentParser(description="PII Redaction Tool")
    parser.add_argument(
        "--input", 
        type=str, 
        default=os.path.join(INPUT_DIR, "red_herring_prospectus.docx"),
        help="Path to the input DOCX file."
    )
    parser.add_argument(
        "--output", 
        type=str, 
        default=os.path.join(OUTPUT_DIR, "redacted.docx"),
        help="Path to the output redacted DOCX file."
    )
    return parser.parse_args()

def main():
    args = parse_args()
    
    logger.info("Starting PII Redaction Process...")
    logger.info(f"Input file: {args.input}")
    logger.info(f"Output file: {args.output}")
    
    try:
        # --- Phase 2: Document Parser ---
        parser = DocumentParser(args.input)
        blocks = parser.extract_blocks()
        logger.info(f"Total Blocks Extracted: {len(blocks)}")
        
        # --- Phase 3: Regex Detection ---
        regex_detector = RegexDetector()
        regex_entities = regex_detector.detect(blocks)
        
        # --- Phase 4: spaCy Detection ---
        spacy_detector = SpaCyDetector()
        spacy_entities = spacy_detector.detect(blocks)
        
        # --- Phase 5: Presidio Detection ---
        presidio_detector = PresidioDetector()
        presidio_entities = presidio_detector.detect(blocks)
        
        # --- Phase 6: Entity Merger ---
        merger = EntityMerger()
        final_entities = merger.merge(regex_entities, spacy_entities, presidio_entities)
        
        # --- Phase 7: Replacement Manager ---
        replacer_mgr = ReplacementManager()
        replacer_mgr.assign_replacements(final_entities)
        
        # --- Phase 8: Document Replacer ---
        doc_replacer = DocumentReplacer(args.output)
        doc_replacer.replace_entities(blocks, final_entities, parser.document)
        
        # --- Phase 9: Evaluation ---
        evaluator = PIIEvaluator("evaluation")
        evaluator.export_predictions(final_entities)
        
        if os.path.exists("evaluation/ground_truth.csv"):
            evaluator.evaluate()
        else:
            logger.info("No ground truth found. Skipping evaluation.")
            evaluator.evaluate() # Calls it to generate the empty report template
            
        logger.info("--- Final Output ---")
        logger.info(f"Original document path: {args.input}")
        logger.info(f"Output document path: {args.output}")
        logger.info(f"Total entities replaced: {len(final_entities)}")
        logger.info("Process completed successfully.")
            
    except FileNotFoundError as e:
        logger.error(f"File Error: {e}")
        sys.exit(1)
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
