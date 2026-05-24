"""
DOCX Document Processor
Extracts text, tables, and images from Word documents
"""
from docx import Document
from docx.table import Table
from docx.oxml.ns import qn
import io
from typing import Dict, List, Any
from utils.helpers import format_table_as_text, sanitize_text


class DOCXProcessor:
    """Process DOCX documents and extract content."""
    
    def __init__(self):
        self.supported_extensions = ["docx"]
    
    def process(self, file_bytes: bytes, filename: str) -> Dict[str, Any]:
        """
        Process a DOCX file and extract all content.
        
        Args:
            file_bytes: Raw bytes of the DOCX file
            filename: Original filename
        
        Returns:
            Dictionary containing extracted content
        """
        result = {
            "text_content": [],
            "tables": [],
            "images": [],
            "metadata": {
                "filename": filename,
                "type": "docx",
                "total_pages": 0  # DOCX doesn't have fixed pages
            }
        }
        
        # Open document from bytes
        doc_file = io.BytesIO(file_bytes)
        doc = Document(doc_file)
        
        # Extract text from paragraphs
        current_section = []
        section_num = 1
        
        for para in doc.paragraphs:
            text = para.text.strip()
            if text:
                # Check if this is a heading (new section)
                if para.style.name.startswith('Heading'):
                    # Save previous section if exists
                    if current_section:
                        section_text = "\n".join(current_section)
                        if section_text.strip():
                            result["text_content"].append({
                                "section": section_num,
                                "content": sanitize_text(section_text),
                                "type": "text"
                            })
                            section_num += 1
                        current_section = []
                    
                    # Start new section with heading
                    current_section.append(f"## {text}")
                else:
                    current_section.append(text)
        
        # Don't forget the last section
        if current_section:
            section_text = "\n".join(current_section)
            if section_text.strip():
                result["text_content"].append({
                    "section": section_num,
                    "content": sanitize_text(section_text),
                    "type": "text"
                })
        
        # Extract tables
        for table_idx, table in enumerate(doc.tables, start=1):
            table_data = self._extract_table_data(table)
            if table_data:
                table_text = format_table_as_text(
                    table_data,
                    table_index=table_idx
                )
                result["tables"].append({
                    "table_index": table_idx,
                    "raw_data": table_data,
                    "formatted_text": table_text,
                    "type": "table"
                })
        
        # Extract images
        image_idx = 1
        for rel in doc.part.rels.values():
            if "image" in rel.reltype:
                try:
                    image_data = rel.target_part.blob
                    # Determine image type from content type
                    content_type = rel.target_part.content_type
                    if "png" in content_type:
                        img_type = "png"
                    elif "jpeg" in content_type or "jpg" in content_type:
                        img_type = "jpeg"
                    else:
                        img_type = "png"  # default
                    
                    result["images"].append({
                        "image_index": image_idx,
                        "image_bytes": image_data,
                        "image_type": img_type,
                        "type": "image"
                    })
                    image_idx += 1
                except Exception as e:
                    print(f"Warning: Could not extract image: {e}")
        
        # Estimate pages (rough estimate based on content)
        total_chars = sum(len(t["content"]) for t in result["text_content"])
        result["metadata"]["total_pages"] = max(1, total_chars // 3000)  # ~3000 chars per page
        
        return result
    
    def _extract_table_data(self, table: Table) -> List[List[str]]:
        """Extract data from a DOCX table as a 2D list."""
        data = []
        for row in table.rows:
            row_data = []
            for cell in row.cells:
                row_data.append(cell.text.strip())
            data.append(row_data)
        return data
    
    def get_summary(self, result: Dict[str, Any]) -> str:
        """Generate a summary of extracted content."""
        return (
            f"📝 {result['metadata']['filename']}\n"
            f"   • ~{result['metadata']['total_pages']} halaman (estimasi)\n"
            f"   • {len(result['text_content'])} bagian teks\n"
            f"   • {len(result['tables'])} tabel\n"
            f"   • {len(result['images'])} gambar"
        )
