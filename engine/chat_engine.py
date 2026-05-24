"""
Chat Engine
Handles conversation with OpenAI using RAG (Retrieval Augmented Generation)
"""
from openai import OpenAI
from typing import List, Dict, Any, Optional, Generator
import re
import config
from engine.knowledge_store import KnowledgeStore


class ChatEngine:
    """
    Chat engine that uses RAG to answer questions about documents.
    """
    
    def __init__(self, knowledge_store: KnowledgeStore):
        self.client = OpenAI(api_key=config.OPENAI_API_KEY)
        self.knowledge_store = knowledge_store
        self.conversation_history: List[Dict[str, str]] = []
        self.max_history = 10  # Keep last N exchanges
    
    def clear_history(self):
        """Clear conversation history."""
        self.conversation_history = []
    
    def _extract_sheet_filter(self, query: str) -> Optional[str]:
        """Extract sheet name from query if mentioned."""
        # Common patterns for sheet reference
        patterns = [
            r'sheet\s+["\']?(\w+)["\']?',
            r'di\s+sheet\s+["\']?(\w+)["\']?',
            r'pada\s+sheet\s+["\']?(\w+)["\']?',
            r'shee[t]?\s+["\']?(\w+)["\']?',  # typo tolerant
        ]
        
        query_lower = query.lower()
        for pattern in patterns:
            match = re.search(pattern, query_lower)
            if match:
                return match.group(1).upper()
        
        return None
    
    def _build_context(self, query: str) -> str:
        """
        Build context from relevant document chunks.
        
        Args:
            query: User's question
        
        Returns:
            Formatted context string
        """
        # Check if user mentions specific sheet
        sheet_filter = self._extract_sheet_filter(query)
        
        # Search for relevant chunks
        relevant_chunks = self.knowledge_store.search(query)
        
        if not relevant_chunks:
            return "Tidak ada konteks dokumen yang relevan ditemukan."
        
        # Extract important keywords from query for prioritization
        query_lower = query.lower()
        important_keywords = []
        
        # Common keywords to look for
        keyword_patterns = ['tidak mengalir', 'normal', 'notice', 'warning', 'error', 'gagal', 'berhasil']
        for kw in keyword_patterns:
            if kw in query_lower:
                important_keywords.append(kw)
        
        # If sheet is mentioned, ONLY include chunks from that sheet
        if sheet_filter:
            # Separate chunks by sheet
            matching_sheet = []
            other_chunks = []
            
            for chunk in relevant_chunks:
                sheet_name = chunk["metadata"].get("sheet_name", "").upper()
                if sheet_name == sheet_filter:
                    matching_sheet.append(chunk)
                else:
                    other_chunks.append(chunk)
            
            # Within matching sheet, prioritize chunks containing keywords
            if important_keywords:
                with_keywords = []
                without_keywords = []
                
                for chunk in matching_sheet:
                    content_lower = chunk["content"].lower()
                    has_keyword = any(kw in content_lower for kw in important_keywords)
                    if has_keyword:
                        # Count keyword occurrences for sorting
                        count = sum(content_lower.count(kw) for kw in important_keywords)
                        with_keywords.append((chunk, count))
                    else:
                        without_keywords.append(chunk)
                
                # Sort by keyword count (descending)
                with_keywords.sort(key=lambda x: x[1], reverse=True)
                matching_sheet = [c[0] for c in with_keywords] + without_keywords
            
            # ONLY use matching sheet chunks (don't include other sheets)
            # This prevents data contamination from other sheets
            relevant_chunks = matching_sheet
            
            if not relevant_chunks:
                return f"Tidak ada data ditemukan di sheet {sheet_filter}."
        
        # Build context string
        context_parts = ["=== KONTEKS DARI DOKUMEN ===\n"]
        
        if sheet_filter:
            context_parts.append(f"[Filter: Sheet {sheet_filter} diprioritaskan]\n")
        
        if important_keywords:
            context_parts.append(f"[Kata kunci dicari: {', '.join(important_keywords)}]\n")
        
        # Track items found for summary
        items_found = []
        
        for idx, chunk in enumerate(relevant_chunks, 1):
            metadata = chunk["metadata"]
            content = chunk["content"]
            
            # Build source reference
            source_parts = []
            if "document" in metadata:
                source_parts.append(f"Dokumen: {metadata['document']}")
            if "page" in metadata:
                source_parts.append(f"Halaman {metadata['page']}")
            if "section" in metadata:
                source_parts.append(f"Bagian {metadata['section']}")
            if "sheet_name" in metadata:
                source_parts.append(f"Sheet: {metadata['sheet_name']}")
            if metadata.get("type") == "table":
                source_parts.append("(Tabel)")
            if metadata.get("type") == "image_description":
                source_parts.append("(Deskripsi Gambar)")
            
            source_str = " | ".join(source_parts) if source_parts else "Sumber tidak diketahui"
            
            # Mark chunks containing keywords
            keyword_marker = ""
            if important_keywords:
                content_lower = content.lower()
                found_kw = [kw for kw in important_keywords if kw in content_lower]
                if found_kw:
                    count = sum(content_lower.count(kw) for kw in found_kw)
                    keyword_marker = f" ⚠️ MENGANDUNG {count}x kata kunci!"
                    
                    # Extract items for summary (for table data)
                    for line in content.split('\n'):
                        line_lower = line.lower()
                        if any(kw in line_lower for kw in important_keywords):
                            parts = line.split('|')
                            if len(parts) >= 4:
                                no = parts[0].strip()
                                nama = parts[3].strip()[:60]
                                if no and nama and no not in ['No', 'Column1', '']:
                                    items_found.append(f"No.{no}: {nama}")
            
            context_parts.append(f"[{idx}] {source_str}{keyword_marker}")
            context_parts.append(content)
            context_parts.append("")  # Empty line separator
        
        # Add summary at the end as reminder (deduplicated)
        if items_found:
            # Deduplicate based on No.
            unique_items = {}
            for item in items_found:
                # Extract No. as key
                if item.startswith("No."):
                    no = item.split(":")[0]
                    if no not in unique_items:
                        unique_items[no] = item
            
            deduplicated_items = list(unique_items.values())
            
            context_parts.append("=== RINGKASAN DATA YANG DITEMUKAN ===")
            context_parts.append(f"Total item UNIK dengan kata kunci '{', '.join(important_keywords)}': {len(deduplicated_items)}")
            context_parts.append("(Periksa daftar berikut dengan teliti)")
            for item in deduplicated_items:
                context_parts.append(f"  • {item}")
            context_parts.append("")
        
        context_parts.append("=== AKHIR KONTEKS ===")
        
        return "\n".join(context_parts)
    
    def _build_messages(self, query: str, context: str) -> List[Dict[str, str]]:
        """
        Build messages array for OpenAI API.
        
        Args:
            query: User's question
            context: Document context
        
        Returns:
            List of message dictionaries
        """
        messages = [
            {
                "role": "system",
                "content": config.SYSTEM_PROMPT
            }
        ]
        
        # Add conversation history
        for exchange in self.conversation_history[-self.max_history:]:
            messages.append({"role": "user", "content": exchange["user"]})
            messages.append({"role": "assistant", "content": exchange["assistant"]})
        
        # Add current query with context
        user_message = f"""Konteks dokumen:
{context}

Pertanyaan pengguna:
{query}"""
        
        messages.append({"role": "user", "content": user_message})
        
        return messages
    
    def chat(self, query: str, stream: bool = True) -> Generator[str, None, None] | str:
        """
        Process a user query and return response.
        
        Args:
            query: User's question
            stream: Whether to stream the response
        
        Returns:
            If stream=True: Generator yielding response chunks
            If stream=False: Complete response string
        """
        # Build context from documents
        context = self._build_context(query)
        
        # Build messages
        messages = self._build_messages(query, context)
        
        if stream:
            return self._stream_response(query, messages)
        else:
            return self._get_response(query, messages)
    
    def _stream_response(self, query: str, messages: List[Dict]) -> Generator[str, None, None]:
        """Stream response from OpenAI."""
        full_response = ""
        
        stream = self.client.chat.completions.create(
            model=config.CHAT_MODEL,
            messages=messages,
            temperature=config.TEMPERATURE,
            stream=True
        )
        
        for chunk in stream:
            if chunk.choices[0].delta.content:
                content = chunk.choices[0].delta.content
                full_response += content
                yield content
        
        # Store in history
        self.conversation_history.append({
            "user": query,
            "assistant": full_response
        })
    
    def _get_response(self, query: str, messages: List[Dict]) -> str:
        """Get complete response from OpenAI."""
        response = self.client.chat.completions.create(
            model=config.CHAT_MODEL,
            messages=messages,
            temperature=config.TEMPERATURE
        )
        
        assistant_response = response.choices[0].message.content
        
        # Store in history
        self.conversation_history.append({
            "user": query,
            "assistant": assistant_response
        })
        
        return assistant_response
    
    def get_suggested_questions(self) -> List[str]:
        """
        Generate suggested questions based on stored documents.
        
        Returns:
            List of suggested questions
        """
        stats = self.knowledge_store.get_stats()
        
        if stats["total_documents"] == 0:
            return []
        
        # Get a sample of content to generate questions
        sample_results = self.knowledge_store.search(
            "ringkasan isi dokumen informasi penting",
            n_results=3
        )
        
        if not sample_results:
            return [
                "Apa isi utama dari dokumen ini?",
                "Bisa jelaskan informasi penting dalam dokumen?",
                "Ada data atau angka penting yang perlu diperhatikan?"
            ]
        
        # Build sample content
        sample_content = "\n".join([r["content"][:500] for r in sample_results])
        
        # Ask OpenAI to suggest questions
        try:
            response = self.client.chat.completions.create(
                model=config.CHAT_MODEL,
                messages=[
                    {
                        "role": "system",
                        "content": "Anda adalah asisten yang membantu pengguna memahami dokumen. Berikan 3-5 pertanyaan yang mungkin ingin ditanyakan pengguna berdasarkan konten dokumen berikut. Format: satu pertanyaan per baris, tanpa nomor."
                    },
                    {
                        "role": "user",
                        "content": f"Berdasarkan sampel dokumen berikut, sarankan pertanyaan yang relevan:\n\n{sample_content}"
                    }
                ],
                temperature=0.7,
                max_tokens=300
            )
            
            questions = response.choices[0].message.content.strip().split("\n")
            return [q.strip().lstrip("0123456789.-) ") for q in questions if q.strip()][:5]
            
        except Exception:
            return [
                "Apa isi utama dari dokumen ini?",
                "Jelaskan informasi penting dalam dokumen",
                "Ada tabel atau data yang perlu dianalisis?"
            ]
