"""
DOCX Parser module for extracting and preserving text blocks.
"""

import os
from dataclasses import dataclass
from typing import Any, List

import docx
from docx.document import Document
from docx.opc.exceptions import PackageNotFoundError

from src.utils import setup_logger

logger = setup_logger(__name__)


@dataclass
class DocumentBlock:
    """
    Represents an extracted block of text from a DOCX document.
    """
    text: str
    block_type: str
    location: str
    reference: Any


class DocumentParser:
    """
    Parses a DOCX file to extract text from paragraphs, tables, headers, and footers
    while preserving structural information to allow for easy replacement.
    """

    def __init__(self, file_path: str):
        self.file_path = file_path
        self.document = None

    def load_document(self) -> Document:
        """
        Loads the .docx file and validates it.
        Raises meaningful exceptions for missing or invalid files.
        """
        if not os.path.exists(self.file_path):
            raise FileNotFoundError(f"Missing file: {self.file_path}")
        
        try:
            self.document = docx.Document(self.file_path)
        except PackageNotFoundError as e:
            raise ValueError(f"Invalid docx file (not a valid package): {self.file_path}. Error: {e}")
        except Exception as e:
            raise ValueError(f"Invalid docx file: {self.file_path}. Error: {e}")
            
        if not self.document.paragraphs and not self.document.tables and not self.document.sections:
            raise ValueError(f"Empty document: {self.file_path}")
            
        return self.document

    def extract_blocks(self) -> List[DocumentBlock]:
        """
        Extracts text blocks from paragraphs, tables, headers, and footers.
        Only extracts blocks that contain visible text.
        """
        if self.document is None:
            self.load_document()
            
        blocks: List[DocumentBlock] = []
        logger.info("Loading document...")
        
        # Process Paragraphs
        paragraphs = self.document.paragraphs
        logger.info(f"Found {len(paragraphs)} paragraphs")
        for i, para in enumerate(paragraphs):
            if para.text.strip():
                blocks.append(DocumentBlock(
                    text=para.text,
                    block_type="paragraph",
                    location=f"paragraph_{i}",
                    reference=para
                ))
                
        # Process Tables
        tables = self.document.tables
        logger.info(f"Found {len(tables)} tables")
        for t_idx, table in enumerate(tables):
            for r_idx, row in enumerate(table.rows):
                for c_idx, cell in enumerate(row.cells):
                    for p_idx, para in enumerate(cell.paragraphs):
                        if para.text.strip():
                            blocks.append(DocumentBlock(
                                text=para.text,
                                block_type="table_cell",
                                location=f"table_{t_idx}_row_{r_idx}_col_{c_idx}_para_{p_idx}",
                                reference=para
                            ))
                            
        # Process Headers and Footers
        headers_count = 0
        footers_count = 0
        
        for s_idx, section in enumerate(self.document.sections):
            # Headers
            header = section.header
            if header and not header.is_linked_to_previous:
                headers_count += 1
                for p_idx, para in enumerate(header.paragraphs):
                    if para.text.strip():
                        blocks.append(DocumentBlock(
                            text=para.text,
                            block_type="header",
                            location=f"section_{s_idx}_header_para_{p_idx}",
                            reference=para
                        ))
                for t_idx, table in enumerate(header.tables):
                     for r_idx, row in enumerate(table.rows):
                        for c_idx, cell in enumerate(row.cells):
                            for p_idx, para in enumerate(cell.paragraphs):
                                if para.text.strip():
                                    blocks.append(DocumentBlock(
                                        text=para.text,
                                        block_type="header_table_cell",
                                        location=f"section_{s_idx}_header_table_{t_idx}_row_{r_idx}_col_{c_idx}_para_{p_idx}",
                                        reference=para
                                    ))
            
            # Footers
            footer = section.footer
            if footer and not footer.is_linked_to_previous:
                footers_count += 1
                for p_idx, para in enumerate(footer.paragraphs):
                    if para.text.strip():
                        blocks.append(DocumentBlock(
                            text=para.text,
                            block_type="footer",
                            location=f"section_{s_idx}_footer_para_{p_idx}",
                            reference=para
                        ))
                for t_idx, table in enumerate(footer.tables):
                     for r_idx, row in enumerate(table.rows):
                        for c_idx, cell in enumerate(row.cells):
                            for p_idx, para in enumerate(cell.paragraphs):
                                if para.text.strip():
                                    blocks.append(DocumentBlock(
                                        text=para.text,
                                        block_type="footer_table_cell",
                                        location=f"section_{s_idx}_footer_table_{t_idx}_row_{r_idx}_col_{c_idx}_para_{p_idx}",
                                        reference=para
                                    ))
                                    
        logger.info(f"Found {headers_count} headers")
        logger.info(f"Found {footers_count} footers")
        logger.info(f"Extracted {len(blocks)} text blocks")
        
        return blocks
