"""
Document chunking service for RAG.
Splits documents into overlapping chunks for better retrieval.
"""

from __future__ import annotations

import logging
import re
from typing import List

logger = logging.getLogger(__name__)


class DocumentChunker:
    """
    Splits documents into overlapping chunks.
    Handles both Chinese and English text intelligently.
    """

    def __init__(self, chunk_size: int = 600, chunk_overlap: int = 80):
        """
        Initialize the chunker.
        
        Args:
            chunk_size: Target size of each chunk in characters
            chunk_overlap: Number of overlapping characters between chunks
        """
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        
        if chunk_overlap >= chunk_size:
            raise ValueError("chunk_overlap must be less than chunk_size")

    def chunk_text(self, text: str) -> List[str]:
        """
        Split text into overlapping chunks.
        
        Args:
            text: Input text to chunk
            
        Returns:
            List of text chunks
        """
        if not text or not text.strip():
            return []
        
        # Clean the text
        text = self._clean_text(text)
        
        # If text is shorter than chunk_size, return as single chunk
        if len(text) <= self.chunk_size:
            return [text]
        
        chunks = []
        start = 0
        
        while start < len(text):
            # Calculate end position
            end = start + self.chunk_size
            
            # If this is not the last chunk, try to break at a sentence boundary
            if end < len(text):
                end = self._find_break_point(text, start, end)
            
            # Extract chunk
            chunk = text[start:end].strip()
            if chunk:
                chunks.append(chunk)
            
            # Move start position (with overlap)
            start = end - self.chunk_overlap
            
            # Prevent infinite loop
            if start <= chunks.__len__() * self.chunk_size - self.chunk_overlap:
                start = end
        
        logger.debug(f"Split text into {len(chunks)} chunks")
        return chunks

    def _clean_text(self, text: str) -> str:
        """
        Clean and normalize text.
        
        Args:
            text: Input text
            
        Returns:
            Cleaned text
        """
        # Remove excessive whitespace
        text = re.sub(r'\s+', ' ', text)
        
        # Remove excessive newlines (keep paragraph breaks)
        text = re.sub(r'\n{3,}', '\n\n', text)
        
        return text.strip()

    def _find_break_point(self, text: str, start: int, end: int) -> int:
        """
        Find a good break point near the end position.
        Tries to break at sentence boundaries.
        
        Args:
            text: Full text
            start: Start position of chunk
            end: Desired end position
            
        Returns:
            Adjusted end position
        """
        # Look for sentence endings in the last 100 characters
        search_start = max(start, end - 100)
        search_text = text[search_start:end]
        
        # Chinese and English sentence endings
        sentence_endings = ['。', '！', '？', '.', '!', '?', '\n\n']
        
        best_pos = -1
        for ending in sentence_endings:
            pos = search_text.rfind(ending)
            if pos > best_pos:
                best_pos = pos
        
        if best_pos > 0:
            # Found a sentence ending
            return search_start + best_pos + 1
        
        # No sentence ending found, try to break at whitespace
        search_text = text[search_start:end]
        space_pos = search_text.rfind(' ')
        if space_pos > 0:
            return search_start + space_pos + 1
        
        # No good break point, use original end
        return end


def chunk_document(
    text: str,
    chunk_size: int = 600,
    chunk_overlap: int = 80,
) -> List[str]:
    """
    Convenience function to chunk a document.
    
    Args:
        text: Document text
        chunk_size: Target chunk size in characters
        chunk_overlap: Overlap between chunks
        
    Returns:
        List of text chunks
    """
    chunker = DocumentChunker(chunk_size=chunk_size, chunk_overlap=chunk_overlap)
    return chunker.chunk_text(text)
