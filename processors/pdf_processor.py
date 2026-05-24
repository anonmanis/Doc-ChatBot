"""
PDF Document Processor
Extracts text, tables, and images from PDF files
Supports converting pages to images for Vision API analysis
"""
import pdfplumber
from PIL import Image
import io
from typing import Dict, List, Any, Tuple
from utils.helpers import format_table_as_text, sanitize_text


class PDFProcessor:
    """Process PDF documents and extract content."""
    
    def __init__(self):
        self.supported_extensions = ["pdf"]
        # When using Vision API, skip text extraction to avoid confusion
        # Vision API will extract text more accurately from complex layouts
        self.use_vision_only = True  # Changed: rely on Vision API for text extraction
        # Resolution for page images (higher = better quality but more tokens)
        self.image_resolution = 200
    
    def process(self, file_bytes: bytes, filename: str) -> Dict[str, Any]:
        """
        Process a PDF file and extract all content.
        
        Args:
            file_bytes: Raw bytes of the PDF file
            filename: Original filename
        
        Returns:
            Dictionary containing:
            - text_content: List of text content (empty if use_vision_only=True)
            - tables: List of tables (empty if use_vision_only=True)
            - images: List of embedded images
            - page_images: List of full page images for Vision API
            - metadata: Document metadata
        """
        result = {
            "text_content": [],
            "tables": [],
            "images": [],
            "page_images": [],
            "metadata": {
                "filename": filename,
                "type": "pdf",
                "total_pages": 0,
                "processing_mode": "vision_only" if self.use_vision_only else "hybrid"
            }
        }
        
        # Open PDF from bytes
        pdf_file = io.BytesIO(file_bytes)
        
        with pdfplumber.open(pdf_file) as pdf:
            result["metadata"]["total_pages"] = len(pdf.pages)
            
            for page_num, page in enumerate(pdf.pages, start=1):
                
                # If NOT using vision only, extract text and tables
                if not self.use_vision_only:
                    # Extract text
                    text = page.extract_text()
                    if text:
                        cleaned_text = sanitize_text(text)
                        if cleaned_text:
                            result["text_content"].append({
                                "page": page_num,
                                "content": cleaned_text,
                                "type": "text"
                            })
                    
                    # Extract tables
                    tables = page.extract_tables()
                    for table_idx, table in enumerate(tables, start=1):
                        if table and len(table) > 0:
                            has_content = any(
                                any(cell and str(cell).strip() for cell in row)
                                for row in table
                            )
                            if has_content:
                                table_text = format_table_as_text(
                                    table, 
                                    table_index=table_idx, 
                                    page_num=page_num
                                )
                                result["tables"].append({
                                    "page": page_num,
                                    "table_index": table_idx,
                                    "raw_data": table,
                                    "formatted_text": table_text,
                                    "type": "table"
                                })
                
                # Always convert page to image for Vision API
                try:
                    page_image = page.to_image(resolution=self.image_resolution)
                    
                    img_buffer = io.BytesIO()
                    page_image.save(img_buffer, format="PNG")
                    img_bytes = img_buffer.getvalue()
                    
                    result["page_images"].append({
                        "page": page_num,
                        "image_bytes": img_bytes,
                        "image_type": "png",
                        "type": "page_image"
                    })
                except Exception as e:
                    print(f"Warning: Could not convert page {page_num} to image: {e}")
        
        return result
    
    def get_summary(self, result: Dict[str, Any]) -> str:
        """Generate a summary of extracted content."""
        mode = result["metadata"].get("processing_mode", "hybrid")
        page_img_count = len(result.get('page_images', []))
        
        if mode == "vision_only":
            return (
                f"📄 {result['metadata']['filename']}\n"
                f"   • {result['metadata']['total_pages']} halaman\n"
                f"   • Mode: Vision API (akurasi tinggi)\n"
                f"   • {page_img_count} halaman akan dianalisis"
            )
        else:
            return (
                f"📄 {result['metadata']['filename']}\n"
                f"   • {result['metadata']['total_pages']} halaman\n"
                f"   • {len(result['text_content'])} bagian teks\n"
                f"   • {len(result['tables'])} tabel\n"
                f"   • {page_img_count} halaman untuk Vision API"
            )
