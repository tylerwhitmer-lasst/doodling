"""Document processing utilities for extracting text and metadata."""

import logging
from pathlib import Path
from typing import Dict, Optional, Any
import PyPDF2

logger = logging.getLogger(__name__)


class DocumentProcessor:
    """Processor for handling and extracting information from court documents."""

    @staticmethod
    def extract_text_from_pdf(pdf_path: Path) -> Optional[str]:
        """Extract text content from a PDF file.

        Args:
            pdf_path: Path to the PDF file

        Returns:
            Extracted text or None if extraction fails
        """
        try:
            with open(pdf_path, "rb") as file:
                pdf_reader = PyPDF2.PdfReader(file)
                text_content = []

                for page_num in range(len(pdf_reader.pages)):
                    page = pdf_reader.pages[page_num]
                    text_content.append(page.extract_text())

                return "\n".join(text_content)
        except Exception as e:
            logger.error(f"Error extracting text from {pdf_path}: {e}")
            return None

    @staticmethod
    def get_pdf_metadata(pdf_path: Path) -> Dict[str, Any]:
        """Extract metadata from a PDF file.

        Args:
            pdf_path: Path to the PDF file

        Returns:
            Dictionary containing PDF metadata
        """
        metadata = {
            "filename": pdf_path.name,
            "path": str(pdf_path),
            "size_bytes": pdf_path.stat().st_size,
        }

        try:
            with open(pdf_path, "rb") as file:
                pdf_reader = PyPDF2.PdfReader(file)
                metadata["num_pages"] = len(pdf_reader.pages)

                if pdf_reader.metadata:
                    metadata["title"] = pdf_reader.metadata.get("/Title", "")
                    metadata["author"] = pdf_reader.metadata.get("/Author", "")
                    metadata["subject"] = pdf_reader.metadata.get("/Subject", "")
                    metadata["creator"] = pdf_reader.metadata.get("/Creator", "")
                    metadata["producer"] = pdf_reader.metadata.get("/Producer", "")
                    metadata["creation_date"] = pdf_reader.metadata.get("/CreationDate", "")

        except Exception as e:
            logger.error(f"Error extracting metadata from {pdf_path}: {e}")

        return metadata

    @staticmethod
    def process_document(pdf_path: Path) -> Dict[str, Any]:
        """Process a document and extract both text and metadata.

        Args:
            pdf_path: Path to the PDF file

        Returns:
            Dictionary containing text content and metadata
        """
        result = DocumentProcessor.get_pdf_metadata(pdf_path)
        result["text_content"] = DocumentProcessor.extract_text_from_pdf(pdf_path)
        return result

    @staticmethod
    def process_directory(directory: Path) -> Dict[str, Dict[str, Any]]:
        """Process all PDF files in a directory.

        Args:
            directory: Path to directory containing PDF files

        Returns:
            Dictionary mapping filenames to processed document data
        """
        results = {}

        for pdf_file in directory.glob("*.pdf"):
            logger.info(f"Processing {pdf_file.name}")
            results[pdf_file.name] = DocumentProcessor.process_document(pdf_file)

        return results

    @staticmethod
    def create_summary(document_data: Dict[str, Any], max_length: int = 500) -> str:
        """Create a brief summary of a document.

        Args:
            document_data: Processed document data
            max_length: Maximum length of summary in characters

        Returns:
            Summary string
        """
        summary_parts = []

        if "title" in document_data and document_data["title"]:
            summary_parts.append(f"Title: {document_data['title']}")

        if "num_pages" in document_data:
            summary_parts.append(f"Pages: {document_data['num_pages']}")

        if "text_content" in document_data and document_data["text_content"]:
            text = document_data["text_content"]
            preview = text[:max_length] + "..." if len(text) > max_length else text
            summary_parts.append(f"\nContent preview:\n{preview}")

        return "\n".join(summary_parts)
