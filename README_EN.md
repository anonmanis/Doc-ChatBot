# 📄 Document Chat Assistant

A chatbot for analyzing documents using the OpenAI API. Upload documents in various formats and ask anything about their contents!

## ✨ Features

- **Multi-format Support**: PDF, DOCX, XLSX, PNG, JPG
- **Complete Extraction**: Text, tables, and images
- **Vision AI**: Analyze images, diagrams, flowcharts, and floor plans using GPT-4o Vision
- **RAG (Retrieval Augmented Generation)**: Accurate answers based on document context
- **Streaming Response**: Real-time responses like ChatGPT
- **Session-based**: Simple without database persistence

## 🏗️ Architecture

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
│  PDF/DOCX/XLSX → text + tables + images             │
└─────────────────────────────────────────────────────┘
                          │
                          ▼
┌─────────────────────────────────────────────────────┐
│              IMAGE ANALYZER (GPT-4o Vision)          │
│  Images/Diagrams/Flowcharts → Text descriptions     │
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

- Ubuntu 22.04 (or similar Linux)
- Python 3.10+
- OpenAI API Key

## 🚀 Installation

### Quick Start (Ubuntu 22.04)

```bash
# Clone or copy project
cd doc-chatbot

# Run setup script
chmod +x setup.sh
./setup.sh

# Edit .env and add your API key
nano .env

# Activate virtual environment
source venv/bin/activate

# Run the application
streamlit run app.py
```

### Windows

```powershell
# Create venv
python -m venv .venv 

# Activate venv
.venv\Scripts\activate

# Install requirements
pip install -r requirements.txt
```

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
# Edit .env and add your OPENAI_API_KEY

# 5. Run
streamlit run app.py
```

## ⚙️ Configuration

Edit `.env` file:

```env
# Required
OPENAI_API_KEY=sk-your-api-key-here

# Optional (defaults already set)
CHAT_MODEL=gpt-4o-mini        # Model for chat
VISION_MODEL=gpt-4o            # Model for image analysis
EMBEDDING_MODEL=text-embedding-3-small
```

Edit `config.py` for advanced configuration:

```python
# Chunking
CHUNK_SIZE = 1000      # Tokens per chunk
CHUNK_OVERLAP = 200    # Overlap between chunks

# Retrieval
MAX_CONTEXT_CHUNKS = 5  # Number of chunks for context

# Chat
TEMPERATURE = 0.3       # Response creativity (0-1)
```

## 📁 Project Structure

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

## 💡 Usage

1. **Upload Documents**
   - Click the upload area or drag & drop files
   - You can upload multiple files at once
   - Click "Process Documents"

2. **Wait for Processing**
   - Text and table extraction
   - Image analysis with Vision API (if any)
   - Storage to vector database

3. **Start Chatting**
   - Type your question in the chat box
   - Or click on suggested questions

### Example Questions

- "What is the summary of this document?"
- "Provide an analysis of the building materials in the table"
- "Which material is the most expensive?"
- "Explain the flowchart on page 5"
- "What are the project phases based on the timeline?"

## 💰 API Cost Estimates

| Component | Model | Cost |
|-----------|-------|------|
| Chat | GPT-4o-mini | $0.15/1M input, $0.60/1M output |
| Vision | GPT-4o | $2.50/1M input, $10/1M output + ~765 tokens/image |
| Embedding | text-embedding-3-small | $0.02/1M tokens |

**Estimate per 100-page document:**
- Without images: ~$0.10 - $0.50
- With 10 images: ~$0.50 - $2.00

## 🔧 Troubleshooting

### Error: OPENAI_API_KEY not found
```bash
# Make sure .env exists and contains your API key
cat .env
# Should show: OPENAI_API_KEY=sk-xxx
```

### Error: Module not found
```bash
# Make sure virtual environment is active
source venv/bin/activate
pip install -r requirements.txt
```

### PDF cannot be read
```bash
# Install poppler-utils
sudo apt-get install poppler-utils
```

### OCR for scanned documents
```bash
# Install tesseract
sudo apt-get install tesseract-ocr tesseract-ocr-ind
```

## 🚀 Production Deployment

For production, add:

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

3. **SSL with Let's Encrypt**
```bash
sudo apt install certbot python3-certbot-nginx
sudo certbot --nginx -d your-domain.com
```

## 📝 License

MIT License - Free to use for any purpose.

## 🤝 Contributing

Pull requests welcome! For major changes, please open an issue first.
