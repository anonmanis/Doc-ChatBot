# 📄 Document Chat Assistant

Chatbot untuk menganalisis dokumen menggunakan OpenAI API. Upload dokumen dalam berbagai format dan tanyakan apa saja tentang isinya!

## ✨ Fitur

- **Multi-format Support**: PDF, DOCX, XLSX, PNG, JPG
- **Ekstraksi Lengkap**: Teks, tabel, dan gambar
- **Vision AI**: Analisis gambar, diagram, flowchart, dan denah menggunakan GPT-4o Vision
- **RAG (Retrieval Augmented Generation)**: Jawaban akurat berdasarkan konteks dokumen
- **Streaming Response**: Respon real-time seperti ChatGPT
- **Session-based**: Simpel tanpa database persistence

## 🏗️ Arsitektur

```
┌─────────────────────────────────────────────────────┐
│                    STREAMLIT UI                      │
│  ┌──────────────┐    ┌──────────────────────────┐   │
│  │ Upload Area  │    │      Chat Interface      │   │
│  └──────────────┘    └──────────────────────────┘   │
└─────────────────────────────────────────────────────┘
                          │
                          ▼
┌─────────────────────────────────────────────────────┐
│              DOCUMENT PROCESSOR                      │
│  PDF/DOCX/XLSX → teks + tabel + gambar              │
└─────────────────────────────────────────────────────┘
                          │
                          ▼
┌─────────────────────────────────────────────────────┐
│              IMAGE ANALYZER (GPT-4o Vision)          │
│  Gambar/Diagram/Flowchart → Deskripsi teks          │
└─────────────────────────────────────────────────────┘
                          │
                          ▼
┌─────────────────────────────────────────────────────┐
│              KNOWLEDGE STORE (ChromaDB)              │
│  Chunking + Embedding → Vector Storage              │
└─────────────────────────────────────────────────────┘
                          │
                          ▼
┌─────────────────────────────────────────────────────┐
│                 CHAT ENGINE (RAG)                    │
│  Query → Retrieve Context → GPT-4o-mini → Answer    │
└─────────────────────────────────────────────────────┘
```

## 📋 Requirements

- Ubuntu 22.04 (atau Linux serupa)
- Python 3.10+
- OpenAI API Key

## 🚀 Instalasi

### Quick Start (Ubuntu 22.04)

```bash
# Clone atau copy project
cd doc-chatbot

# Jalankan setup script
chmod +x setup.sh
./setup.sh

# Edit .env dan masukkan API key
nano .env

# Aktifkan virtual environment
source venv/bin/activate

# Jalankan aplikasi
streamlit run app.py
```

Windows

# Create venv
python -m venv .venv 

# Activate venv
.venv\Scripts\activate

# install requirements
pip install -r requirements.txt

### Manual Installation

```bash
# 1. Install system dependencies
sudo apt-get update
sudo apt-get install -y python3.10 python3.10-venv python3-pip \
    poppler-utils tesseract-ocr tesseract-ocr-ind

# 2. Create virtual environment
python3.10 -m venv venv
source venv/bin/activate

# 3. Install Python packages
pip install -r requirements.txt

# 4. Setup environment
cp .env.example .env
# Edit .env dan masukkan OPENAI_API_KEY

# 5. Run
streamlit run app.py
```

## ⚙️ Konfigurasi

Edit file `.env`:

```env
# Wajib
OPENAI_API_KEY=sk-your-api-key-here

# Optional (sudah ada default)
CHAT_MODEL=gpt-4o-mini        # Model untuk chat
VISION_MODEL=gpt-4o            # Model untuk analisis gambar
EMBEDDING_MODEL=text-embedding-3-small
```

Edit `config.py` untuk konfigurasi lanjutan:

```python
# Chunking
CHUNK_SIZE = 1000      # Token per chunk
CHUNK_OVERLAP = 200    # Overlap antar chunk

# Retrieval
MAX_CONTEXT_CHUNKS = 5  # Jumlah chunk untuk konteks

# Chat
TEMPERATURE = 0.3       # Kreativitas response (0-1)
```

## 📁 Struktur Project

```
doc-chatbot/
├── app.py                    # Main Streamlit application
├── config.py                 # Configuration settings
├── requirements.txt          # Python dependencies
├── setup.sh                  # Setup script for Ubuntu
├── .env                      # Environment variables (create from .env.example)
├── .env.example              # Environment template
│
├── processors/               # Document processors
│   ├── __init__.py
│   ├── pdf_processor.py      # PDF extraction
│   ├── docx_processor.py     # Word document extraction
│   ├── xlsx_processor.py     # Excel extraction
│   └── image_processor.py    # Image analysis with Vision API
│
├── engine/                   # Core engine
│   ├── __init__.py
│   ├── knowledge_store.py    # ChromaDB vector store
│   └── chat_engine.py        # RAG chat logic
│
└── utils/                    # Utilities
    ├── __init__.py
    └── helpers.py            # Helper functions
```

## 💡 Penggunaan

1. **Upload Dokumen**
   - Klik area upload atau drag & drop file
   - Bisa upload multiple files sekaligus
   - Klik "Proses Dokumen"

2. **Tunggu Proses**
   - Ekstraksi teks dan tabel
   - Analisis gambar dengan Vision API (jika ada)
   - Penyimpanan ke vector database

3. **Mulai Chat**
   - Ketik pertanyaan di chat box
   - Atau klik pertanyaan yang disarankan

### Contoh Pertanyaan

- "Apa ringkasan dari dokumen ini?"
- "Berikan analisa bahan bangunan yang ada di tabel"
- "Material apa yang paling mahal?"
- "Jelaskan diagram alur yang ada di halaman 5"
- "Apa saja tahapan pengerjaan berdasarkan timeline?"

## 💰 Estimasi Biaya API

| Komponen | Model | Biaya |
|----------|-------|-------|
| Chat | GPT-4o-mini | $0.15/1M input, $0.60/1M output |
| Vision | GPT-4o | $2.50/1M input, $10/1M output + ~765 tokens/gambar |
| Embedding | text-embedding-3-small | $0.02/1M tokens |

**Estimasi per dokumen 100 halaman:**
- Tanpa gambar: ~$0.10 - $0.50
- Dengan 10 gambar: ~$0.50 - $2.00

## 🔧 Troubleshooting

### Error: OPENAI_API_KEY tidak ditemukan
```bash
# Pastikan .env sudah dibuat dan berisi API key
cat .env
# Harus ada: OPENAI_API_KEY=sk-xxx
```

### Error: Module not found
```bash
# Pastikan virtual environment aktif
source venv/bin/activate
pip install -r requirements.txt
```

### PDF tidak bisa dibaca
```bash
# Install poppler-utils
sudo apt-get install poppler-utils
```

### OCR untuk dokumen scan
```bash
# Install tesseract
sudo apt-get install tesseract-ocr tesseract-ocr-ind
```

## 🚀 Production Deployment

Untuk production, tambahkan:

1. **Nginx Reverse Proxy**
```nginx
server {
    listen 80;
    server_name your-domain.com;
    
    location / {
        proxy_pass http://localhost:8501;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host $host;
    }
}
```

2. **Systemd Service**
```ini
[Unit]
Description=Document Chat Assistant
After=network.target

[Service]
Type=simple
User=ubuntu
WorkingDirectory=/path/to/doc-chatbot
Environment=PATH=/path/to/doc-chatbot/venv/bin
ExecStart=/path/to/doc-chatbot/venv/bin/streamlit run app.py --server.port 8501
Restart=always

[Install]
WantedBy=multi-user.target
```

3. **SSL dengan Let's Encrypt**
```bash
sudo apt install certbot python3-certbot-nginx
sudo certbot --nginx -d your-domain.com
```

## 📝 License

MIT License - Bebas digunakan untuk keperluan apapun.

## 🤝 Contributing

Pull requests welcome! Untuk perubahan besar, buka issue terlebih dahulu.
