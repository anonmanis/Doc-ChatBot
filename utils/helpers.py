"""
Utility functions for Document Chatbot
"""
import tiktoken
import base64
from pathlib import Path
from typing import List, Tuple
import config


def count_tokens(text: str, model: str = "gpt-4o-mini") -> int:
    """Count the number of tokens in a text string."""
    try:
        encoding = tiktoken.encoding_for_model(model)
    except KeyError:
        encoding = tiktoken.get_encoding("cl100k_base")
    return len(encoding.encode(text))


def chunk_text(text: str, chunk_size: int = None, overlap: int = None) -> List[str]:
    """
    Split text into chunks based on token count.
    
    Args:
        text: The text to chunk
        chunk_size: Maximum tokens per chunk
        overlap: Number of overlapping tokens between chunks
    
    Returns:
        List of text chunks
    """
    chunk_size = chunk_size or config.CHUNK_SIZE
    overlap = overlap or config.CHUNK_OVERLAP
    
    try:
        encoding = tiktoken.encoding_for_model(config.CHAT_MODEL)
    except KeyError:
        encoding = tiktoken.get_encoding("cl100k_base")
    
    tokens = encoding.encode(text)
    chunks = []
    
    start = 0
    while start < len(tokens):
        end = start + chunk_size
        chunk_tokens = tokens[start:end]
        chunk_text = encoding.decode(chunk_tokens)
        chunks.append(chunk_text)
        start = end - overlap
        
        # Prevent infinite loop for very small texts
        if start >= len(tokens):
            break
    
    return chunks


def encode_image_to_base64(image_path: str) -> str:
    """Encode an image file to base64 string."""
    with open(image_path, "rb") as image_file:
        return base64.b64encode(image_file.read()).decode("utf-8")


def encode_image_bytes_to_base64(image_bytes: bytes) -> str:
    """Encode image bytes to base64 string."""
    return base64.b64encode(image_bytes).decode("utf-8")


def get_file_extension(filename: str) -> str:
    """Get the file extension from a filename."""
    return Path(filename).suffix.lower().lstrip(".")


def format_table_as_text(table: List[List], table_index: int = None, page_num: int = None) -> str:
    """
    Format a table (list of lists) as readable text.
    
    Args:
        table: 2D list representing the table
        table_index: Optional table number
        page_num: Optional page number
    
    Returns:
        Formatted string representation of the table
    """
    if not table or not table[0]:
        return ""
    
    # Build header
    header_parts = []
    if page_num is not None:
        header_parts.append(f"Halaman {page_num}")
    if table_index is not None:
        header_parts.append(f"Tabel {table_index}")
    
    header = f"[{', '.join(header_parts)}]" if header_parts else "[Tabel]"
    
    # Format table content
    lines = [header]
    
    # Calculate column widths
    col_widths = []
    for col_idx in range(len(table[0])):
        max_width = 0
        for row in table:
            if col_idx < len(row) and row[col_idx]:
                max_width = max(max_width, len(str(row[col_idx])))
        col_widths.append(min(max_width, 50))  # Cap at 50 chars
    
    # Format rows
    for row_idx, row in enumerate(table):
        formatted_cells = []
        for col_idx, cell in enumerate(row):
            cell_str = str(cell) if cell else ""
            formatted_cells.append(cell_str)
        
        # Join cells with separator
        line = " | ".join(formatted_cells)
        lines.append(line)
        
        # Add separator after header row
        if row_idx == 0:
            lines.append("-" * len(line))
    
    return "\n".join(lines)


def sanitize_text(text: str) -> str:
    """Clean and sanitize text content."""
    if not text:
        return ""
    
    # Remove excessive whitespace
    import re
    text = re.sub(r'\s+', ' ', text)
    text = re.sub(r'\n\s*\n', '\n\n', text)
    
    return text.strip()


def get_mime_type(filename: str) -> str:
    """Get MIME type from filename."""
    ext = get_file_extension(filename)
    mime_types = {
        "pdf": "application/pdf",
        "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        "png": "image/png",
        "jpg": "image/jpeg",
        "jpeg": "image/jpeg"
    }
    return mime_types.get(ext, "application/octet-stream")


def is_supported_format(filename: str) -> bool:
    """Check if file format is supported."""
    ext = get_file_extension(filename)
    return ext in ["pdf", "docx", "xlsx", "png", "jpg", "jpeg"]
