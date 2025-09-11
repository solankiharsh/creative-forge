"""
Document Processing Service - Comprehensive document text extraction
Handles PDF, DOCX, PPTX, TXT, MD, and other document formats with OCR support
"""

import io
import logging
from typing import Dict, Any, List
from pathlib import Path

# Document processing imports
try:
    import PyPDF2
    import pdfplumber

    PDF_AVAILABLE = True
except ImportError:
    PDF_AVAILABLE = False

try:
    import fitz  # PyMuPDF

    PYMUPDF_AVAILABLE = True
except ImportError:
    PYMUPDF_AVAILABLE = False

try:
    import pytesseract
    from PIL import Image

    OCR_AVAILABLE = True
except ImportError:
    OCR_AVAILABLE = False

try:
    from docx import Document as DocxDocument

    DOCX_AVAILABLE = True
except ImportError:
    DOCX_AVAILABLE = False

try:
    from pptx import Presentation

    PPTX_AVAILABLE = True
except ImportError:
    PPTX_AVAILABLE = False

try:
    import markdown
    from bs4 import BeautifulSoup

    MARKDOWN_AVAILABLE = True
except ImportError:
    MARKDOWN_AVAILABLE = False

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class DocumentProcessingService:
    """Comprehensive document processing service for various file formats"""

    def __init__(self):
        self.supported_formats = {
            '.pdf': self._extract_pdf_text,
            '.docx': self._extract_docx_text,
            '.doc': self._extract_docx_text,
            '.pptx': self._extract_pptx_text,
            '.ppt': self._extract_pptx_text,
            '.txt': self._extract_text_file,
            '.md': self._extract_markdown_text,
            '.html': self._extract_html_text,
            '.htm': self._extract_html_text,
        }

    def extract_text_from_file(
        self, file_path: str, mime_type: str = None
    ) -> Dict[str, Any]:
        """
        Extract text content from various file types

        Args:
            file_path: Path to the file
            mime_type: MIME type of the file (optional)

        Returns:
            Dict containing extracted text, metadata, and processing info
        """
        try:
            file_path = Path(file_path)
            if not file_path.exists():
                return {
                    'success': False,
                    'error': f'File not found: {file_path}',
                    'content': '',
                    'metadata': {},
                }

            file_extension = file_path.suffix.lower()
            file_size = file_path.stat().st_size

            logger.info(f"📄 Processing document: {file_path.name}")
            logger.info(f"�� File size: {file_size:,} bytes")
            logger.info(f"📋 File extension: {file_extension}")

            # Check if format is supported
            if file_extension not in self.supported_formats:
                return {
                    'success': False,
                    'error': f'Unsupported file format: {file_extension}',
                    'content': '',
                    'metadata': {'file_extension': file_extension},
                }

            # Extract text using appropriate method
            extractor = self.supported_formats[file_extension]
            result = extractor(file_path)

            # Add file metadata
            result['metadata'].update(
                {
                    'filename': file_path.name,
                    'file_size': file_size,
                    'file_extension': file_extension,
                    'mime_type': mime_type,
                }
            )

            if result['success']:
                logger.info(
                    f"✅ Successfully extracted {len(result['content']):,} characters from {file_path.name}"
                )
            else:
                logger.error(
                    f"❌ Failed to extract text from {file_path.name}: {result.get('error', 'Unknown error')}"
                )

            return result

        except Exception as e:
            logger.error(f"❌ Error processing document {file_path}: {e}")
            return {
                'success': False,
                'error': str(e),
                'content': '',
                'metadata': {'filename': Path(file_path).name},
            }

    def _extract_pdf_text(self, file_path: Path) -> Dict[str, Any]:
        """Extract text from PDF files using multiple methods including OCR"""
        content = ""
        metadata = {}
        error = None

        try:
            # Method 1: Try PyMuPDF (fitz) - most robust
            if PYMUPDF_AVAILABLE:
                try:
                    doc = fitz.open(file_path)
                    pages_text = []

                    for page_num in range(doc.page_count):
                        page = doc[page_num]
                        page_text = page.get_text()

                        if page_text.strip():
                            pages_text.append(
                                f"--- Page {page_num + 1} ---\n{page_text}"
                            )
                        else:
                            # If no text found, try OCR on the page image
                            if OCR_AVAILABLE:
                                try:
                                    pix = page.get_pixmap()
                                    img_data = pix.tobytes("png")
                                    img = Image.open(io.BytesIO(img_data))
                                    ocr_text = pytesseract.image_to_string(img)
                                    if ocr_text.strip():
                                        pages_text.append(
                                            f"--- Page {page_num + 1} (OCR) ---\n{ocr_text}"
                                        )
                                except Exception as ocr_e:
                                    logger.warning(
                                        f"OCR failed for page {page_num + 1}: {ocr_e}"
                                    )

                    doc.close()
                    content = "\n\n".join(pages_text)
                    metadata.update(
                        {
                            'total_pages': doc.page_count,
                            'extraction_method': 'PyMuPDF + OCR fallback',
                        }
                    )

                    if content.strip():
                        logger.info(
                            f"✅ PDF extracted using PyMuPDF: {len(content):,} characters"
                        )
                        return {
                            'success': True,
                            'content': content,
                            'metadata': metadata,
                            'error': None,
                        }
                except Exception as e:
                    logger.warning(f"⚠️ PyMuPDF failed: {e}")

            # Method 2: Try pdfplumber (better for complex layouts)
            if PDF_AVAILABLE:
                try:
                    with pdfplumber.open(file_path) as pdf:
                        pages_text = []
                        for i, page in enumerate(pdf.pages):
                            page_text = page.extract_text()
                            if page_text:
                                pages_text.append(f"--- Page {i+1} ---\n{page_text}")

                        content = "\n\n".join(pages_text)
                        metadata.update(
                            {
                                'total_pages': len(pdf.pages),
                                'extraction_method': 'pdfplumber',
                            }
                        )

                        if content.strip():
                            logger.info(
                                f"✅ PDF extracted using pdfplumber: {len(content):,} characters"
                            )
                            return {
                                'success': True,
                                'content': content,
                                'metadata': metadata,
                                'error': None,
                            }
                except Exception as e:
                    logger.warning(f"⚠️ pdfplumber failed: {e}")

            # Method 3: Try PyPDF2 (fallback)
            if PDF_AVAILABLE:
                try:
                    with open(file_path, 'rb') as file:
                        pdf_reader = PyPDF2.PdfReader(file)
                        pages_text = []

                        for i, page in enumerate(pdf_reader.pages):
                            page_text = page.extract_text()
                            if page_text:
                                pages_text.append(f"--- Page {i+1} ---\n{page_text}")

                        content = "\n\n".join(pages_text)
                        metadata.update(
                            {
                                'total_pages': len(pdf_reader.pages),
                                'extraction_method': 'PyPDF2',
                            }
                        )

                        if content.strip():
                            logger.info(
                                f"✅ PDF extracted using PyPDF2: {len(content):,} characters"
                            )
                            return {
                                'success': True,
                                'content': content,
                                'metadata': metadata,
                                'error': None,
                            }
                except Exception as e:
                    logger.warning(f"⚠️ PyPDF2 failed: {e}")

            # Method 4: Try OCR on the entire PDF (for scanned documents)
            if OCR_AVAILABLE and PYMUPDF_AVAILABLE:
                try:
                    doc = fitz.open(file_path)
                    pages_text = []

                    for page_num in range(
                        min(doc.page_count, 10)
                    ):  # Limit to first 10 pages for performance
                        page = doc[page_num]
                        pix = page.get_pixmap()
                        img_data = pix.tobytes("png")
                        img = Image.open(io.BytesIO(img_data))
                        ocr_text = pytesseract.image_to_string(img)

                        if ocr_text.strip():
                            pages_text.append(
                                f"--- Page {page_num + 1} (OCR) ---\n{ocr_text}"
                            )

                    doc.close()
                    content = "\n\n".join(pages_text)
                    metadata.update(
                        {
                            'total_pages': doc.page_count,
                            'extraction_method': 'OCR (scanned document)',
                        }
                    )

                    if content.strip():
                        logger.info(
                            f"✅ PDF extracted using OCR: {len(content):,} characters"
                        )
                        return {
                            'success': True,
                            'content': content,
                            'metadata': metadata,
                            'error': None,
                        }
                except Exception as e:
                    logger.warning(f"⚠️ OCR failed: {e}")

            # If all methods failed
            error = "PDF text extraction failed with all available methods (PyMuPDF, pdfplumber, PyPDF2, OCR)"

        except Exception as e:
            error = f"PDF processing error: {str(e)}"

        return {
            'success': False,
            'content': content,
            'metadata': metadata,
            'error': error,
        }

    def _extract_docx_text(self, file_path: Path) -> Dict[str, Any]:
        """Extract text from DOCX files"""
        if not DOCX_AVAILABLE:
            return {
                'success': False,
                'content': '',
                'metadata': {},
                'error': 'python-docx library not available',
            }

        try:
            doc = DocxDocument(file_path)
            paragraphs = []

            # Extract text from paragraphs
            for paragraph in doc.paragraphs:
                if paragraph.text.strip():
                    paragraphs.append(paragraph.text.strip())

            # Extract text from tables
            for table in doc.tables:
                for row in table.rows:
                    row_text = []
                    for cell in row.cells:
                        if cell.text.strip():
                            row_text.append(cell.text.strip())
                    if row_text:
                        paragraphs.append(" | ".join(row_text))

            content = "\n\n".join(paragraphs)

            return {
                'success': True,
                'content': content,
                'metadata': {
                    'total_paragraphs': len(doc.paragraphs),
                    'total_tables': len(doc.tables),
                    'extraction_method': 'python-docx',
                },
                'error': None,
            }

        except Exception as e:
            return {
                'success': False,
                'content': '',
                'metadata': {},
                'error': f'DOCX processing error: {str(e)}',
            }

    def _extract_pptx_text(self, file_path: Path) -> Dict[str, Any]:
        """Extract text from PPTX files"""
        if not PPTX_AVAILABLE:
            return {
                'success': False,
                'content': '',
                'metadata': {},
                'error': 'python-pptx library not available',
            }

        try:
            prs = Presentation(file_path)
            slides_text = []

            for i, slide in enumerate(prs.slides):
                slide_content = []

                # Extract text from shapes
                for shape in slide.shapes:
                    if hasattr(shape, "text") and shape.text.strip():
                        slide_content.append(shape.text.strip())

                if slide_content:
                    slides_text.append(
                        f"--- Slide {i+1} ---\n" + "\n".join(slide_content)
                    )

            content = "\n\n".join(slides_text)

            return {
                'success': True,
                'content': content,
                'metadata': {
                    'total_slides': len(prs.slides),
                    'extraction_method': 'python-pptx',
                },
                'error': None,
            }

        except Exception as e:
            return {
                'success': False,
                'content': '',
                'metadata': {},
                'error': f'PPTX processing error: {str(e)}',
            }

    def _extract_text_file(self, file_path: Path) -> Dict[str, Any]:
        """Extract text from plain text files"""
        try:
            # Try different encodings
            encodings = ['utf-8', 'utf-16', 'latin-1', 'cp1252']

            for encoding in encodings:
                try:
                    with open(file_path, 'r', encoding=encoding) as file:
                        content = file.read()

                    return {
                        'success': True,
                        'content': content,
                        'metadata': {
                            'encoding': encoding,
                            'extraction_method': 'plain_text',
                        },
                        'error': None,
                    }
                except UnicodeDecodeError:
                    continue

            return {
                'success': False,
                'content': '',
                'metadata': {},
                'error': 'Could not decode text file with any supported encoding',
            }

        except Exception as e:
            return {
                'success': False,
                'content': '',
                'metadata': {},
                'error': f'Text file processing error: {str(e)}',
            }

    def _extract_markdown_text(self, file_path: Path) -> Dict[str, Any]:
        """Extract text from Markdown files"""
        try:
            with open(file_path, 'r', encoding='utf-8') as file:
                markdown_content = file.read()

            if MARKDOWN_AVAILABLE:
                # Convert markdown to HTML then extract text
                html = markdown.markdown(markdown_content)
                soup = BeautifulSoup(html, 'html.parser')
                content = soup.get_text()
            else:
                # Fallback to raw markdown
                content = markdown_content

            return {
                'success': True,
                'content': content,
                'metadata': {
                    'extraction_method': (
                        'markdown' if MARKDOWN_AVAILABLE else 'raw_markdown'
                    )
                },
                'error': None,
            }

        except Exception as e:
            return {
                'success': False,
                'content': '',
                'metadata': {},
                'error': f'Markdown processing error: {str(e)}',
            }

    def _extract_html_text(self, file_path: Path) -> Dict[str, Any]:
        """Extract text from HTML files"""
        try:
            with open(file_path, 'r', encoding='utf-8') as file:
                html_content = file.read()

            if MARKDOWN_AVAILABLE:
                soup = BeautifulSoup(html_content, 'html.parser')
                content = soup.get_text()
            else:
                # Simple fallback - remove HTML tags
                import re

                content = re.sub(r'<[^>]+>', '', html_content)

            return {
                'success': True,
                'content': content,
                'metadata': {
                    'extraction_method': (
                        'beautifulsoup' if MARKDOWN_AVAILABLE else 'regex'
                    )
                },
                'error': None,
            }

        except Exception as e:
            return {
                'success': False,
                'content': '',
                'metadata': {},
                'error': f'HTML processing error: {str(e)}',
            }

    def get_supported_formats(self) -> List[str]:
        """Get list of supported file formats"""
        return list(self.supported_formats.keys())

    def is_format_supported(self, file_extension: str) -> bool:
        """Check if a file format is supported"""
        return file_extension.lower() in self.supported_formats


# Global instance
document_processing_service = DocumentProcessingService()
