"""
Document parsing service for file uploads.

Supports: TXT, PDF, DOCX, MD
"""

from __future__ import annotations

import io
from pathlib import Path
from typing import BinaryIO

try:
    from PyPDF2 import PdfReader
    HAS_PDF = True
except ImportError:
    HAS_PDF = False

try:
    from docx import Document
    HAS_DOCX = True
except ImportError:
    HAS_DOCX = False


class DocumentParser:
    """Parse different document formats to extract text content."""
    
    @staticmethod
    def parse_file(file_content: bytes, filename: str) -> str:
        """
        Parse a file based on its extension.
        
        Args:
            file_content: Binary file content
            filename: Original filename with extension
            
        Returns:
            Extracted text content
            
        Raises:
            ValueError: If file format is not supported
        """
        ext = Path(filename).suffix.lower()
        
        parsers = {
            '.txt': DocumentParser._parse_txt,
            '.md': DocumentParser._parse_txt,
            '.pdf': DocumentParser._parse_pdf,
            '.docx': DocumentParser._parse_docx,
        }
        
        parser = parsers.get(ext)
        if not parser:
            raise ValueError(f"Unsupported file format: {ext}. Supported formats: {', '.join(parsers.keys())}")
        
        return parser(file_content)
    
    @staticmethod
    def _parse_txt(content: bytes) -> str:
        """Parse plain text file."""
        try:
            # Try UTF-8 first
            return content.decode('utf-8')
        except UnicodeDecodeError:
            # Fallback to GBK for Chinese files
            try:
                return content.decode('gbk')
            except UnicodeDecodeError:
                # Last resort: ignore errors
                return content.decode('utf-8', errors='ignore')
    
    @staticmethod
    def _parse_pdf(content: bytes) -> str:
        """Parse PDF file using PyPDF2."""
        if not HAS_PDF:
            raise ValueError("PDF parsing requires PyPDF2 library. Install: pip install PyPDF2")
        
        try:
            pdf_file = io.BytesIO(content)
            reader = PdfReader(pdf_file)
            
            text_parts = []
            for page in reader.pages:
                text = page.extract_text()
                if text:
                    text_parts.append(text)
            
            if not text_parts:
                raise ValueError("No text content found in PDF")
            
            return '\n\n'.join(text_parts)
            
        except Exception as e:
            raise ValueError(f"Failed to parse PDF: {str(e)}")
    
    @staticmethod
    def _parse_docx(content: bytes) -> str:
        """Parse Word document using python-docx."""
        if not HAS_DOCX:
            raise ValueError("DOCX parsing requires python-docx library. Install: pip install python-docx")
        
        try:
            docx_file = io.BytesIO(content)
            doc = Document(docx_file)
            
            text_parts = []
            for paragraph in doc.paragraphs:
                if paragraph.text.strip():
                    text_parts.append(paragraph.text)
            
            # Also extract text from tables
            for table in doc.tables:
                for row in table.rows:
                    row_text = []
                    for cell in row.cells:
                        if cell.text.strip():
                            row_text.append(cell.text)
                    if row_text:
                        text_parts.append(' | '.join(row_text))
            
            if not text_parts:
                raise ValueError("No text content found in DOCX")
            
            return '\n\n'.join(text_parts)
            
        except Exception as e:
            raise ValueError(f"Failed to parse DOCX: {str(e)}")
    
    @staticmethod
    def get_supported_extensions() -> list[str]:
        """Get list of supported file extensions."""
        return ['.txt', '.md', '.pdf', '.docx']
