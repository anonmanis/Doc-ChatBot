"""
Knowledge Store using FAISS
Simpler alternative to ChromaDB - pure in-memory vector storage
"""
import numpy as np
from openai import OpenAI
from typing import List, Dict, Any, Optional
import hashlib
import config
from utils.helpers import chunk_text, count_tokens


class KnowledgeStore:
    """
    Stores and retrieves document knowledge using FAISS.
    Uses OpenAI embeddings for semantic search.
    Pure in-memory - no database dependencies.
    """
    
    def __init__(self):
        # Initialize OpenAI client for embeddings
        self.openai_client = OpenAI(api_key=config.OPENAI_API_KEY)
        
        # In-memory storage
        self.documents: List[str] = []  # Store document chunks
        self.embeddings: List[List[float]] = []  # Store embeddings
        self.metadatas: List[Dict[str, Any]] = []  # Store metadata
        
        # Track stored documents
        self.document_metadata = {}
        
        # Embedding dimension (text-embedding-3-small = 1536)
        self.embedding_dim = 1536
    
    def clear(self):
        """Clear all stored data (for new session)."""
        self.documents = []
        self.embeddings = []
        self.metadatas = []
        self.document_metadata = {}
    
    def _generate_embedding(self, text: str) -> List[float]:
        """Generate embedding for text using OpenAI."""
        response = self.openai_client.embeddings.create(
            model=config.EMBEDDING_MODEL,
            input=text
        )
        return response.data[0].embedding
    
    def _generate_embeddings_batch(self, texts: List[str]) -> List[List[float]]:
        """Generate embeddings for multiple texts."""
        if not texts:
            return []
        
        # Process in batches of 100
        batch_size = 100
        all_embeddings = []
        
        for i in range(0, len(texts), batch_size):
            batch = texts[i:i + batch_size]
            response = self.openai_client.embeddings.create(
                model=config.EMBEDDING_MODEL,
                input=batch
            )
            batch_embeddings = [e.embedding for e in response.data]
            all_embeddings.extend(batch_embeddings)
        
        return all_embeddings
    
    def _cosine_similarity(self, a: List[float], b: List[float]) -> float:
        """Calculate cosine similarity between two vectors."""
        a_np = np.array(a)
        b_np = np.array(b)
        return np.dot(a_np, b_np) / (np.linalg.norm(a_np) * np.linalg.norm(b_np))
    
    def add_document(
        self, 
        processed_data: Dict[str, Any],
        progress_callback: Optional[callable] = None
    ) -> Dict[str, Any]:
        """
        Add processed document data to the knowledge store.
        
        Args:
            processed_data: Output from document processors
            progress_callback: Optional callback(status_message)
        
        Returns:
            Summary of what was stored
        """
        stored_info = {
            "text_chunks": 0,
            "table_chunks": 0,
            "image_descriptions": 0,
            "total_chunks": 0
        }
        
        all_chunks = []
        all_metadatas = []
        
        doc_name = processed_data["metadata"]["filename"]
        
        # Process text content
        if progress_callback:
            progress_callback("Memproses konten teks...")
        
        for text_item in processed_data.get("text_content", []):
            content = text_item["content"]
            
            # Chunk if too long
            if count_tokens(content) > config.CHUNK_SIZE:
                chunks = chunk_text(content)
            else:
                chunks = [content]
            
            for chunk_idx, chunk in enumerate(chunks):
                metadata = {
                    "document": doc_name,
                    "type": "text",
                    "chunk_index": chunk_idx,
                }
                
                # Add page/section info if available
                if "page" in text_item:
                    metadata["page"] = text_item["page"]
                if "section" in text_item:
                    metadata["section"] = text_item["section"]
                
                all_chunks.append(chunk)
                all_metadatas.append(metadata)
                stored_info["text_chunks"] += 1
        
        # Process tables - use larger chunk size to keep data together
        if progress_callback:
            progress_callback("Memproses tabel...")
        
        # For tables, use 2x chunk size to keep more rows together
        table_chunk_size = config.CHUNK_SIZE * 2
        
        for table_item in processed_data.get("tables", []):
            content = table_item["formatted_text"]
            
            # Chunk if too long, but with larger chunks for tables
            if count_tokens(content) > table_chunk_size:
                chunks = chunk_text(content, chunk_size=table_chunk_size, overlap=config.CHUNK_OVERLAP * 2)
            else:
                chunks = [content]
            
            for chunk_idx, chunk in enumerate(chunks):
                metadata = {
                    "document": doc_name,
                    "type": "table",
                    "chunk_index": chunk_idx,
                    "total_chunks": len(chunks),
                    "table_index": table_item.get("table_index", 0)
                }
                
                if "page" in table_item:
                    metadata["page"] = table_item["page"]
                if "sheet_name" in table_item:
                    metadata["sheet_name"] = table_item["sheet_name"]
                
                all_chunks.append(chunk)
                all_metadatas.append(metadata)
                stored_info["table_chunks"] += 1
        
        # Process image descriptions (if already analyzed)
        if progress_callback:
            progress_callback("Memproses deskripsi gambar...")
        
        for img_desc in processed_data.get("image_descriptions", []):
            content = img_desc["description"]
            
            metadata = {
                "document": doc_name,
                "type": "image_description",
                "image_index": img_desc.get("image_index", 0)
            }
            
            if "page" in img_desc:
                metadata["page"] = img_desc["page"]
            
            all_chunks.append(content)
            all_metadatas.append(metadata)
            stored_info["image_descriptions"] += 1
        
        # Generate embeddings and store
        if all_chunks:
            if progress_callback:
                progress_callback(f"Membuat embeddings untuk {len(all_chunks)} chunks...")
            
            # Generate embeddings
            new_embeddings = self._generate_embeddings_batch(all_chunks)
            
            # Add to storage
            self.documents.extend(all_chunks)
            self.embeddings.extend(new_embeddings)
            self.metadatas.extend(all_metadatas)
        
        stored_info["total_chunks"] = len(all_chunks)
        
        # Store document metadata
        self.document_metadata[doc_name] = {
            "metadata": processed_data["metadata"],
            "stored_info": stored_info
        }
        
        return stored_info
    
    def search(
        self, 
        query: str, 
        n_results: int = None,
        filter_metadata: Dict[str, Any] = None
    ) -> List[Dict[str, Any]]:
        """
        Search for relevant chunks based on query.
        Uses hybrid approach: semantic search + keyword matching.
        
        Args:
            query: Search query
            n_results: Number of results to return
            filter_metadata: Optional metadata filter (not implemented for simplicity)
        
        Returns:
            List of relevant chunks with metadata
        """
        n_results = n_results or config.MAX_CONTEXT_CHUNKS
        
        if not self.documents:
            return []
        
        # Generate query embedding for semantic search
        query_embedding = self._generate_embedding(query)
        
        # Calculate semantic similarities
        semantic_scores = []
        for idx, doc_embedding in enumerate(self.embeddings):
            sim = self._cosine_similarity(query_embedding, doc_embedding)
            semantic_scores.append((idx, sim))
        
        # Calculate keyword matching scores
        query_lower = query.lower()
        query_words = set(query_lower.split())
        
        keyword_scores = []
        for idx, doc in enumerate(self.documents):
            doc_lower = doc.lower()
            
            # Count exact phrase matches (higher weight)
            phrase_matches = 0
            for phrase_len in range(min(5, len(query_words)), 0, -1):
                words = query_lower.split()
                for i in range(len(words) - phrase_len + 1):
                    phrase = ' '.join(words[i:i+phrase_len])
                    if len(phrase) > 3:  # Skip very short phrases
                        phrase_matches += doc_lower.count(phrase) * phrase_len
            
            # Count individual word matches
            word_matches = sum(1 for word in query_words if len(word) > 2 and word in doc_lower)
            
            # Combined keyword score (normalized)
            keyword_score = (phrase_matches * 2 + word_matches) / (len(query_words) + 1)
            keyword_scores.append((idx, keyword_score))
        
        # Normalize scores
        max_semantic = max(s[1] for s in semantic_scores) if semantic_scores else 1
        max_keyword = max(s[1] for s in keyword_scores) if keyword_scores and max(s[1] for s in keyword_scores) > 0 else 1
        
        # Combine scores (70% semantic, 30% keyword)
        combined_scores = []
        for idx in range(len(self.documents)):
            semantic = next(s[1] for s in semantic_scores if s[0] == idx) / max_semantic
            keyword = next(s[1] for s in keyword_scores if s[0] == idx) / max_keyword if max_keyword > 0 else 0
            
            # Boost documents that contain key query terms
            boost = 1.0
            important_terms = [w for w in query_words if len(w) > 4]
            for term in important_terms:
                if term in self.documents[idx].lower():
                    boost += 0.1
            
            combined = (0.7 * semantic + 0.3 * keyword) * boost
            combined_scores.append((idx, combined))
        
        # Sort by combined score (descending)
        combined_scores.sort(key=lambda x: x[1], reverse=True)
        
        # Get top results
        formatted_results = []
        for idx, score in combined_scores[:n_results]:
            result_entry = {
                "content": self.documents[idx],
                "metadata": self.metadatas[idx],
                "distance": 1 - score  # Convert score to distance
            }
            formatted_results.append(result_entry)
        
        return formatted_results
    
    def get_all_documents(self) -> List[str]:
        """Get list of all stored document names."""
        return list(self.document_metadata.keys())
    
    def get_document_info(self, doc_name: str) -> Optional[Dict[str, Any]]:
        """Get metadata for a specific document."""
        return self.document_metadata.get(doc_name)
    
    def get_stats(self) -> Dict[str, Any]:
        """Get statistics about stored data."""
        return {
            "total_documents": len(self.document_metadata),
            "total_chunks": len(self.documents),
            "documents": list(self.document_metadata.keys())
        }
