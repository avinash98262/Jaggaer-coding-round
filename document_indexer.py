"""Document Indexing System - Creates searchable index without embeddings"""

import json
from typing import List, Dict
from rank_bm25 import BM25Okapi
import os


class DocumentIndexer:
    """Indexes documents for BM25-based retrieval"""
    
    def __init__(self, chunk_size: int = 300, overlap: int = 50):
        self.chunk_size = chunk_size
        self.overlap = overlap
        self.documents = []
        self.bm25_index = None
        self.tokenized_docs = []
        
    def load_documents(self, doc_list: List[Dict]) -> None:
        """
        Load documents into the indexer.
        
        Args:
            doc_list: List of dicts with 'id', 'title', 'content' keys
        """
        self.documents = doc_list
        self._create_chunks()
        self._build_bm25_index()
        
    def _create_chunks(self) -> None:
        """Split documents into overlapping chunks"""
        self.chunks = []
        
        for doc in self.documents:
            content = doc.get('content', '')
            title = doc.get('title', 'Untitled')
            doc_id = doc.get('id', '')
            
            # Create chunks with overlap
            for i in range(0, len(content), self.chunk_size - self.overlap):
                chunk_text = content[i:i + self.chunk_size]
                self.chunks.append({
                    'doc_id': doc_id,
                    'title': title,
                    'content': chunk_text,
                    'start_pos': i,
                    'end_pos': i + len(chunk_text)
                })
    
    def _build_bm25_index(self) -> None:
        """Build BM25 index from document chunks"""
        # Tokenize chunks (simple whitespace tokenization)
        self.tokenized_docs = [
            chunk['content'].lower().split() 
            for chunk in self.chunks
        ]
        
        # Build BM25 index
        self.bm25_index = BM25Okapi(self.tokenized_docs)
    
    def retrieve(self, query: str, top_k: int = 5) -> List[Dict]:
        """
        Retrieve top-k chunks relevant to query using BM25.
        
        Args:
            query: Search query
            top_k: Number of top results to return
            
        Returns:
            List of relevant chunks with scores
        """
        if self.bm25_index is None:
            return []
        
        # Tokenize query
        query_tokens = query.lower().split()
        
        # Get BM25 scores
        scores = self.bm25_index.get_scores(query_tokens)
        
        # Get top-k indices
        top_indices = sorted(
            range(len(scores)), 
            key=lambda i: scores[i], 
            reverse=True
        )[:top_k]
        
        # Return results
        results = []
        for idx in top_indices:
            if scores[idx] > 0:  # Only include positive scores
                results.append({
                    'chunk': self.chunks[idx],
                    'score': float(scores[idx]),
                    'chunk_index': idx
                })
        
        return results
    
    def save_index(self, filepath: str) -> None:
        """Save index to disk"""
        index_data = {
            'documents': self.documents,
            'chunks': self.chunks
        }
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(index_data, f, indent=2, ensure_ascii=False)
    
    def load_index(self, filepath: str) -> None:
        """Load index from disk"""
        with open(filepath, 'r', encoding='utf-8') as f:
            index_data = json.load(f)
        self.documents = index_data['documents']
        self.chunks = index_data['chunks']
        self._build_bm25_index()
