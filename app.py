"""
Document Chat Assistant - Streamlit Application
A PoC chatbot for analyzing uploaded documents using OpenAI
"""
import streamlit as st
from typing import Dict, Any, List
import time

# Import local modules
import config
from processors import PDFProcessor, DOCXProcessor, XLSXProcessor, ImageProcessor
from engine import KnowledgeStore, ChatEngine
from utils.helpers import get_file_extension, is_supported_format

# Page configuration
st.set_page_config(
    page_title="Document Chat Assistant",
    page_icon="📄",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for better UI
st.markdown("""
<style>
    .stApp {
        max-width: 1200px;
        margin: 0 auto;
    }
    .upload-section {
        padding: 20px;
        border-radius: 10px;
        border: 2px dashed #ccc;
        margin-bottom: 20px;
    }
    .chat-message {
        padding: 15px;
        border-radius: 10px;
        margin: 10px 0;
    }
    .user-message {
        background-color: #e3f2fd;
        margin-left: 20%;
    }
    .assistant-message {
        background-color: #f5f5f5;
        margin-right: 20%;
    }
    .doc-info {
        background-color: #e8f5e9;
        padding: 15px;
        border-radius: 8px;
        margin: 10px 0;
    }
    .suggested-question {
        cursor: pointer;
        padding: 8px 12px;
        background-color: #fff;
        border: 1px solid #ddd;
        border-radius: 20px;
        margin: 5px;
        display: inline-block;
    }
    .suggested-question:hover {
        background-color: #e3f2fd;
        border-color: #2196f3;
    }
</style>
""", unsafe_allow_html=True)


def initialize_session_state():
    """Initialize Streamlit session state variables."""
    if "knowledge_store" not in st.session_state:
        st.session_state.knowledge_store = KnowledgeStore()
    
    if "chat_engine" not in st.session_state:
        st.session_state.chat_engine = ChatEngine(st.session_state.knowledge_store)
    
    if "processors" not in st.session_state:
        st.session_state.processors = {
            "pdf": PDFProcessor(),
            "docx": DOCXProcessor(),
            "xlsx": XLSXProcessor(),
            "image": ImageProcessor()
        }
    
    if "messages" not in st.session_state:
        st.session_state.messages = []
    
    if "documents_loaded" not in st.session_state:
        st.session_state.documents_loaded = []
    
    if "document_summaries" not in st.session_state:
        st.session_state.document_summaries = []
    
    if "suggested_questions" not in st.session_state:
        st.session_state.suggested_questions = []


def get_processor(filename: str):
    """Get appropriate processor based on file extension."""
    ext = get_file_extension(filename)
    
    if ext == "pdf":
        return st.session_state.processors["pdf"]
    elif ext == "docx":
        return st.session_state.processors["docx"]
    elif ext in ["xlsx", "xls"]:
        return st.session_state.processors["xlsx"]
    elif ext in ["png", "jpg", "jpeg", "gif", "webp"]:
        return st.session_state.processors["image"]
    else:
        return None


def process_document(uploaded_file) -> Dict[str, Any]:
    """Process an uploaded document."""
    filename = uploaded_file.name
    file_bytes = uploaded_file.read()
    
    # Get appropriate processor
    processor = get_processor(filename)
    
    if processor is None:
        raise ValueError(f"Format file tidak didukung: {filename}")
    
    # Process the document
    result = processor.process(file_bytes, filename)
    
    return result, processor


def analyze_images(processed_data: Dict[str, Any], progress_placeholder) -> Dict[str, Any]:
    """Analyze images and page images in the document using Vision API."""
    images = processed_data.get("images", [])
    page_images = processed_data.get("page_images", [])
    
    # Combine both types - prioritize page_images for better context
    all_images = page_images + images  # page_images first
    
    if not all_images:
        return processed_data
    
    image_processor = st.session_state.processors["image"]
    
    total_count = len(all_images)
    page_count = len(page_images)
    img_count = len(images)
    
    msg = f"🖼️ Menganalisis {total_count} item dengan Vision API"
    if page_count > 0:
        msg += f" ({page_count} halaman"
        if img_count > 0:
            msg += f", {img_count} gambar"
        msg += ")"
    progress_placeholder.info(msg)
    
    # Create progress bar
    progress_bar = progress_placeholder.progress(0)
    
    def update_progress(current, total):
        progress_bar.progress(current / total)
    
    # Analyze all images
    image_descriptions = image_processor.analyze_images_batch(
        all_images,
        progress_callback=update_progress
    )
    
    # Add descriptions to processed data
    processed_data["image_descriptions"] = image_descriptions
    
    progress_placeholder.success(f"✅ {total_count} item berhasil dianalisis")
    
    return processed_data


def reset_session():
    """Reset the entire session."""
    st.session_state.knowledge_store.clear()
    st.session_state.chat_engine.clear_history()
    st.session_state.messages = []
    st.session_state.documents_loaded = []
    st.session_state.document_summaries = []
    st.session_state.suggested_questions = []


def main():
    """Main application."""
    initialize_session_state()
    
    # Check API key
    if not config.OPENAI_API_KEY:
        st.error("⚠️ OPENAI_API_KEY tidak ditemukan! Silakan set di file .env")
        st.code("OPENAI_API_KEY=sk-or-your-openrouter-key-here", language="bash")
        st.stop()
    
    # Header
    st.title("📄 Document Chat Assistant")
    st.markdown("Upload dokumen Anda dan tanyakan apa saja tentang isinya!")
    
    # Sidebar for document management
    with st.sidebar:
        st.header("📁 Dokumen")
        
        # File uploader
        uploaded_files = st.file_uploader(
            "Upload dokumen",
            type=["pdf", "docx", "xlsx", "png", "jpg", "jpeg"],
            accept_multiple_files=True,
            help="Format yang didukung: PDF, DOCX, XLSX, PNG, JPG"
        )
        
        # Process button
        if uploaded_files:
            if st.button("🔄 Proses Dokumen", type="primary", use_container_width=True):
                process_uploaded_files(uploaded_files)
        
        # Show loaded documents
        if st.session_state.documents_loaded:
            st.markdown("---")
            st.subheader("📚 Dokumen Dimuat")
            
            for summary in st.session_state.document_summaries:
                st.markdown(summary)
            
            # Stats
            stats = st.session_state.knowledge_store.get_stats()
            st.info(f"Total: {stats['total_chunks']} chunks tersimpan")
            
            # Reset button
            st.markdown("---")
            if st.button("🗑️ Reset & Mulai Ulang", use_container_width=True):
                reset_session()
                st.rerun()
        
        # Model info
        st.markdown("---")
        st.caption(f"Model Chat: {config.CHAT_MODEL}")
        st.caption(f"Model Vision: {config.VISION_MODEL}")
    
    # Main chat area
    if not st.session_state.documents_loaded:
        # Show welcome message when no documents loaded
        st.markdown("""
        ### 👋 Selamat Datang!
        
        Untuk memulai:
        1. **Upload dokumen** di panel sebelah kiri
        2. Klik **Proses Dokumen**
        3. Mulai **bertanya** tentang isi dokumen
        
        #### Format yang didukung:
        - 📄 **PDF** - termasuk tabel dan gambar
        - 📝 **DOCX** - Word document
        - 📊 **XLSX** - Excel spreadsheet
        - 🖼️ **PNG/JPG** - Gambar (akan dianalisis dengan AI Vision)
        
        #### Contoh pertanyaan:
        - *"Apa ringkasan dari dokumen ini?"*
        - *"Berikan analisa data pada tabel di halaman 5"*
        - *"Material apa yang paling mahal berdasarkan tabel?"*
        - *"Jelaskan diagram alur yang ada dalam dokumen"*
        """)
    else:
        # Show chat interface
        display_chat_interface()


def process_uploaded_files(uploaded_files):
    """Process all uploaded files."""
    progress_container = st.container()
    
    with progress_container:
        main_progress = st.progress(0)
        status_text = st.empty()
        detail_placeholder = st.empty()
        
        total_files = len(uploaded_files)
        processed_data_list = []
        
        for idx, uploaded_file in enumerate(uploaded_files):
            filename = uploaded_file.name
            
            # Skip if already loaded
            if filename in st.session_state.documents_loaded:
                status_text.info(f"⏭️ {filename} sudah dimuat, melewati...")
                continue
            
            status_text.info(f"📂 Memproses ({idx + 1}/{total_files}): {filename}")
            
            try:
                # Process document
                detail_placeholder.text("Mengekstrak konten...")
                processed_data, processor = process_document(uploaded_file)
                
                # Analyze images if present (including page_images from PDF)
                if processed_data.get("images") or processed_data.get("page_images"):
                    processed_data = analyze_images(processed_data, detail_placeholder)
                
                # Add to knowledge store
                detail_placeholder.text("Menyimpan ke knowledge base...")
                stored_info = st.session_state.knowledge_store.add_document(
                    processed_data,
                    progress_callback=lambda msg: detail_placeholder.text(msg)
                )
                
                # Store summary
                summary = processor.get_summary(processed_data)
                st.session_state.document_summaries.append(summary)
                st.session_state.documents_loaded.append(filename)
                
                processed_data_list.append(processed_data)
                
            except Exception as e:
                st.error(f"❌ Error memproses {filename}: {str(e)}")
                continue
            
            main_progress.progress((idx + 1) / total_files)
        
        # Generate suggested questions
        if processed_data_list:
            detail_placeholder.text("Menyiapkan saran pertanyaan...")
            st.session_state.suggested_questions = st.session_state.chat_engine.get_suggested_questions()
        
        status_text.success("✅ Semua dokumen berhasil diproses!")
        detail_placeholder.empty()
        
        time.sleep(1)
        st.rerun()


def display_chat_interface():
    """Display the chat interface."""
    # Suggested questions
    if st.session_state.suggested_questions and not st.session_state.messages:
        st.markdown("#### 💡 Pertanyaan yang disarankan:")
        cols = st.columns(len(st.session_state.suggested_questions))
        for i, question in enumerate(st.session_state.suggested_questions[:3]):
            with cols[i]:
                if st.button(question, key=f"suggested_{i}", use_container_width=True):
                    handle_user_input(question)
                    st.rerun()
    
    # Chat history
    chat_container = st.container()
    
    with chat_container:
        for message in st.session_state.messages:
            with st.chat_message(message["role"]):
                st.markdown(message["content"])
    
    # Chat input
    if prompt := st.chat_input("Ketik pertanyaan Anda di sini..."):
        handle_user_input(prompt)


def handle_user_input(user_input: str):
    """Handle user input and generate response."""
    # Add user message
    st.session_state.messages.append({"role": "user", "content": user_input})
    
    # Display user message
    with st.chat_message("user"):
        st.markdown(user_input)
    
    # Generate and display assistant response
    with st.chat_message("assistant"):
        response_placeholder = st.empty()
        full_response = ""
        
        # Stream response
        for chunk in st.session_state.chat_engine.chat(user_input, stream=True):
            full_response += chunk
            response_placeholder.markdown(full_response + "▌")
        
        response_placeholder.markdown(full_response)
    
    # Add assistant message to history
    st.session_state.messages.append({"role": "assistant", "content": full_response})


if __name__ == "__main__":
    main()
