from docx import Document
import os

def load_docx_text(file_path: str) -> str:
    """Load text content from a .docx file"""
    try:
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"Document not found: {file_path}")
        
        doc = Document(file_path)
        text_content = []
        
        for paragraph in doc.paragraphs:
            if paragraph.text.strip():
                text_content.append(paragraph.text.strip())
        
        return "\n".join(text_content)
    except Exception as e:
        raise Exception(f"Error loading document {file_path}: {str(e)}")