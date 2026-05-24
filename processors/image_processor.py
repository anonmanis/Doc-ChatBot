"""
Image Processor
Analyzes images using OpenAI Vision API
"""
from openai import OpenAI
import base64
import io
from PIL import Image
from typing import Dict, Any, List, Optional
import config
from utils.helpers import encode_image_bytes_to_base64


class ImageProcessor:
    """Process and analyze images using Vision API."""
    
    def __init__(self):
        self.client = OpenAI(api_key=config.OPENAI_API_KEY)
        self.supported_extensions = ["png", "jpg", "jpeg", "gif", "webp"]
        
        # Prompt for analyzing different types of images
        self.analysis_prompts = {
            "general": """Analisis gambar ini secara detail. Jelaskan:
1. Jenis gambar (foto, diagram, flowchart, tabel, grafik, denah, dll)
2. Konten utama yang terlihat
3. Teks yang ada dalam gambar (jika ada)
4. Data atau informasi penting yang dapat diambil
5. Konteks atau kegunaan gambar

Berikan deskripsi yang lengkap dan informatif dalam bahasa Indonesia.""",

            "page_image": """Anda adalah OCR dan data extractor yang sangat teliti. Analisis halaman dokumen ini dan ekstrak SEMUA informasi dengan AKURAT.

## INSTRUKSI PENTING:
1. Baca setiap elemen visual SECARA TERPISAH - jangan mencampurkan data dari chart/tabel yang berbeda
2. Untuk setiap PIE CHART atau DONUT CHART:
   - Identifikasi JUDUL chart terlebih dahulu
   - Ekstrak SETIAP segmen dengan format: "Label: Persentase%"
   - Pastikan label dan angka BERPASANGAN dengan benar (lihat posisi label dan segmennya)
3. Jika ada BEBERAPA chart dalam satu halaman, pisahkan dengan jelas menggunakan header

## FORMAT OUTPUT:

### [Judul Section/Chart 1]
- Item 1: nilai
- Item 2: nilai
...

### [Judul Section/Chart 2]
- Item 1: nilai
- Item 2: nilai
...

### Teks Lainnya
[Salin teks penting lainnya]

### Logo/Brand yang Terlihat
[Daftar logo jika ada]

## PERINGATAN:
- JANGAN mencampurkan data antar chart yang berbeda
- PASTIKAN setiap angka dipasangkan dengan label yang BENAR
- Perhatikan POSISI VISUAL label terhadap segmen chart
- Jika tidak yakin, sebutkan ketidakpastiannya""",

            "table": """Gambar ini tampaknya berisi tabel atau data tabular.
Ekstrak semua informasi dalam tabel:
1. Header kolom
2. Setiap baris data
3. Total atau summary jika ada
4. Catatan atau keterangan

Format sebagai teks yang terstruktur agar mudah dibaca.""",

            "diagram": """Gambar ini tampaknya berisi diagram atau flowchart.
Jelaskan secara detail:
1. Jenis diagram (flowchart, org chart, architecture, dll)
2. Komponen-komponen utama
3. Hubungan antar komponen (arah panah, koneksi)
4. Alur proses jika ini adalah flowchart
5. Informasi penting lainnya

Deskripsikan sedemikian rupa agar orang yang tidak melihat gambar dapat memahami isinya.""",

            "floor_plan": """Gambar ini tampaknya berisi denah atau layout.
Jelaskan secara detail:
1. Jenis denah (bangunan, ruangan, site plan)
2. Area atau ruangan yang teridentifikasi
3. Ukuran atau skala jika terlihat
4. Posisi relatif antar ruangan/area
5. Fitur khusus (pintu, jendela, fasilitas)

Deskripsikan secara sistematis dari berbagai sudut pandang."""
        }
    
    def process(self, file_bytes: bytes, filename: str) -> Dict[str, Any]:
        """
        Process an image file.
        
        Args:
            file_bytes: Raw bytes of the image
            filename: Original filename
        
        Returns:
            Dictionary containing image information
        """
        result = {
            "text_content": [],
            "tables": [],
            "images": [],
            "metadata": {
                "filename": filename,
                "type": "image",
                "total_pages": 1
            }
        }
        
        # Get image info
        try:
            img = Image.open(io.BytesIO(file_bytes))
            img_format = img.format or "PNG"
            img_size = img.size
            result["metadata"]["image_size"] = f"{img_size[0]}x{img_size[1]}"
            result["metadata"]["image_format"] = img_format
        except Exception as e:
            print(f"Warning: Could not read image metadata: {e}")
            img_format = "PNG"
        
        # Store image for later analysis
        result["images"].append({
            "image_index": 1,
            "image_bytes": file_bytes,
            "image_type": img_format.lower(),
            "type": "image",
            "filename": filename
        })
        
        return result
    
    def analyze_image(
        self, 
        image_bytes: bytes, 
        image_type: str = "png",
        context: str = "",
        prompt_type: str = "general"
    ) -> str:
        """
        Analyze an image using OpenAI Vision API.
        
        Args:
            image_bytes: Raw image bytes
            image_type: Image format (png, jpg, etc)
            context: Additional context about the image
            prompt_type: Type of analysis prompt to use
        
        Returns:
            Text description of the image
        """
        # Encode image to base64
        base64_image = encode_image_bytes_to_base64(image_bytes)
        
        # Select appropriate prompt
        prompt = self.analysis_prompts.get(prompt_type, self.analysis_prompts["general"])
        
        if context:
            prompt = f"{context}\n\n{prompt}"
        
        # Determine media type
        media_type = f"image/{image_type}"
        if image_type == "jpg":
            media_type = "image/jpeg"
        
        try:
            response = self.client.chat.completions.create(
                model=config.VISION_MODEL,
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "text",
                                "text": prompt
                            },
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": f"data:{media_type};base64,{base64_image}",
                                    "detail": "high"
                                }
                            }
                        ]
                    }
                ],
                max_tokens=2000,
                temperature=0.3
            )
            
            return response.choices[0].message.content
            
        except Exception as e:
            return f"[Error menganalisis gambar: {str(e)}]"
    
    def analyze_images_batch(
        self, 
        images: List[Dict[str, Any]],
        progress_callback: Optional[callable] = None
    ) -> List[Dict[str, Any]]:
        """
        Analyze multiple images and return descriptions.
        
        Args:
            images: List of image dictionaries with image_bytes and metadata
            progress_callback: Optional callback function(current, total)
        
        Returns:
            List of dictionaries with image descriptions
        """
        results = []
        total = len(images)
        
        for idx, img_data in enumerate(images):
            if progress_callback:
                progress_callback(idx + 1, total)
            
            # Determine prompt type based on image type
            img_type = img_data.get("type", "image")
            if img_type == "page_image":
                prompt_type = "page_image"
            else:
                prompt_type = "general"
            
            # Analyze the image
            description = self.analyze_image(
                image_bytes=img_data["image_bytes"],
                image_type=img_data.get("image_type", "png"),
                prompt_type=prompt_type
            )
            
            # Create result entry
            result_entry = {
                "image_index": img_data.get("image_index", idx + 1),
                "page": img_data.get("page", None),
                "description": description,
                "type": "image_description",
                "source_type": img_type  # Track if this was a page_image
            }
            
            results.append(result_entry)
        
        return results
    
    def get_summary(self, result: Dict[str, Any]) -> str:
        """Generate a summary of the image."""
        size = result["metadata"].get("image_size", "unknown")
        format_type = result["metadata"].get("image_format", "unknown")
        
        return (
            f"🖼️ {result['metadata']['filename']}\n"
            f"   • Format: {format_type}\n"
            f"   • Ukuran: {size}\n"
            f"   • Menunggu analisis Vision API"
        )
