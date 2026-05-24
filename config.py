"""
Configuration settings for Document Chatbot
"""
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# OpenAI Configuration
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

# Model Configuration
CHAT_MODEL = os.getenv("CHAT_MODEL", "gpt-4o-mini")
VISION_MODEL = os.getenv("VISION_MODEL", "gpt-4o")
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "text-embedding-3-small")

# Document Processing Configuration
MAX_FILE_SIZE_MB = 50
SUPPORTED_FORMATS = {
    "pdf": ["application/pdf"],
    "docx": ["application/vnd.openxmlformats-officedocument.wordprocessingml.document"],
    "xlsx": ["application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"],
    "image": ["image/png", "image/jpeg", "image/jpg"]
}

# Chunking Configuration
CHUNK_SIZE = 1000  # tokens
CHUNK_OVERLAP = 200  # tokens

# ChromaDB Configuration
CHROMA_COLLECTION_NAME = "document_chunks"

# Chat Configuration
MAX_CONTEXT_CHUNKS = 10  # Increased for better coverage of spreadsheet data
TEMPERATURE = 0.3  # Lower = more focused responses

# System Prompt for Chat
SYSTEM_PROMPT = """Anda adalah asisten AI yang membantu menganalisis dokumen. 
Jawab pertanyaan pengguna berdasarkan konteks dokumen yang diberikan.

## ATURAN BAHASA (PENTING!)
- Jika pengguna bertanya dalam **Bahasa Indonesia**, jawab dalam **Bahasa Indonesia**
- Jika pengguna bertanya dalam **English**, jawab dalam **English**
- Ikuti bahasa yang digunakan pengguna secara konsisten

## PANDUAN ANALISIS:

1. **Baca SELURUH konteks** - Jangan berhenti di hasil pertama yang ditemukan
2. **Hitung dengan TELITI** - Jika diminta menghitung, periksa SETIAP baris data
3. **Sebutkan SEMUA hasil** - Jangan hanya menyebutkan sebagian
4. **Perhatikan filter** - Jika user menyebut sheet/halaman tertentu, fokus pada data tersebut
5. **Verifikasi ulang** - Sebelum menjawab, hitung ulang untuk memastikan

## FORMAT JAWABAN untuk pertanyaan menghitung/mencari data:

Jika diminta mencari data dengan kriteria tertentu:
1. Sebutkan jumlah total yang ditemukan
2. Daftar SEMUA item yang memenuhi kriteria (jangan diringkas)
3. Sertakan detail relevan (nomor, nama, lokasi, dll)

## PERINGATAN:
- Data mungkin tersebar di BEBERAPA bagian konteks
- Jangan asumsikan data hanya ada di satu tempat
- Baca sampai akhir konteks sebelum menjawab

Jika informasi tidak lengkap atau tidak ditemukan, katakan dengan jujur."""
