"""
XLSX Document Processor
Extracts data from Excel spreadsheets
"""
import pandas as pd
import io
from typing import Dict, List, Any
from utils.helpers import format_table_as_text


class XLSXProcessor:
    """Process XLSX documents and extract content."""
    
    def __init__(self):
        self.supported_extensions = ["xlsx", "xls"]
    
    def process(self, file_bytes: bytes, filename: str) -> Dict[str, Any]:
        """
        Process an XLSX file and extract all content.
        
        Args:
            file_bytes: Raw bytes of the XLSX file
            filename: Original filename
        
        Returns:
            Dictionary containing extracted content
        """
        result = {
            "text_content": [],
            "tables": [],
            "images": [],  # Excel images not extracted in PoC
            "metadata": {
                "filename": filename,
                "type": "xlsx",
                "total_pages": 0,
                "sheets": []
            }
        }
        
        # Open Excel from bytes
        excel_file = io.BytesIO(file_bytes)
        
        # Read all sheets
        xlsx = pd.ExcelFile(excel_file)
        sheet_names = xlsx.sheet_names
        result["metadata"]["sheets"] = sheet_names
        result["metadata"]["total_pages"] = len(sheet_names)
        
        for sheet_idx, sheet_name in enumerate(sheet_names, start=1):
            # Read sheet as dataframe
            df = pd.read_excel(xlsx, sheet_name=sheet_name)
            
            if df.empty:
                continue
            
            # Convert dataframe to table format
            # Include header row
            headers = df.columns.tolist()
            data_rows = df.values.tolist()
            
            # Clean up data (convert NaN to empty string, replace newlines)
            cleaned_headers = [str(h).replace('\n', ' ').replace('\r', ' ') if pd.notna(h) else "" for h in headers]
            cleaned_rows = []
            for row in data_rows:
                cleaned_row = [str(cell).replace('\n', ' ').replace('\r', ' ') if pd.notna(cell) else "" for cell in row]
                cleaned_rows.append(cleaned_row)
            
            table_data = [cleaned_headers] + cleaned_rows
            
            # Format as text
            table_text = self._format_sheet_as_text(
                sheet_name=sheet_name,
                table_data=table_data,
                df=df
            )
            
            result["tables"].append({
                "sheet_name": sheet_name,
                "sheet_index": sheet_idx,
                "raw_data": table_data,
                "formatted_text": table_text,
                "type": "table",
                "rows": len(df),
                "columns": len(df.columns)
            })
            
            # Also create a text summary for the sheet
            summary = self._create_sheet_summary(sheet_name, df)
            result["text_content"].append({
                "sheet": sheet_name,
                "content": summary,
                "type": "text"
            })
        
        return result
    
    def _format_sheet_as_text(self, sheet_name: str, table_data: List[List], df: pd.DataFrame) -> str:
        """Format an Excel sheet as readable text."""
        lines = [f"[Sheet: {sheet_name}]"]
        lines.append(f"Ukuran: {len(df)} baris x {len(df.columns)} kolom")
        lines.append("")
        
        # Format table with headers
        if table_data:
            # For PoC: include ALL data to ensure nothing is missed
            # The chunking mechanism in knowledge_store will handle large data
            display_data = table_data
            
            if len(table_data) > 100:
                lines.append(f"(Data lengkap: {len(table_data)} baris)")
            
            # Format each row
            for idx, row in enumerate(display_data):
                row_str = " | ".join(str(cell)[:50] for cell in row)  # Truncate long cells
                lines.append(row_str)
                if idx == 0:
                    lines.append("-" * min(len(row_str), 100))
        
        return "\n".join(lines)
    
    def _create_sheet_summary(self, sheet_name: str, df: pd.DataFrame) -> str:
        """Create a text summary of the sheet contents."""
        summary_parts = [f"Sheet '{sheet_name}' berisi {len(df)} baris data dengan kolom:"]
        
        for col in df.columns:
            col_type = str(df[col].dtype)
            non_null = df[col].count()
            
            # Get sample values
            sample_values = df[col].dropna().head(3).tolist()
            sample_str = ", ".join(str(v)[:30] for v in sample_values)
            
            # Numeric summary
            if pd.api.types.is_numeric_dtype(df[col]):
                try:
                    min_val = df[col].min()
                    max_val = df[col].max()
                    summary_parts.append(
                        f"  • {col}: numerik, range {min_val} - {max_val}"
                    )
                except:
                    summary_parts.append(f"  • {col}: {col_type}")
            else:
                unique_count = df[col].nunique()
                summary_parts.append(
                    f"  • {col}: {unique_count} nilai unik, contoh: {sample_str}"
                )
        
        return "\n".join(summary_parts)
    
    def get_summary(self, result: Dict[str, Any]) -> str:
        """Generate a summary of extracted content."""
        sheets_info = ", ".join(result["metadata"]["sheets"][:5])
        if len(result["metadata"]["sheets"]) > 5:
            sheets_info += f" +{len(result['metadata']['sheets']) - 5} lainnya"
        
        total_rows = sum(t.get("rows", 0) for t in result["tables"])
        
        return (
            f"📊 {result['metadata']['filename']}\n"
            f"   • {len(result['metadata']['sheets'])} sheet: {sheets_info}\n"
            f"   • Total {total_rows} baris data\n"
            f"   • {len(result['tables'])} tabel"
        )
