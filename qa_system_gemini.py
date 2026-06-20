"""Document Q&A System using Gemini API with minimal cost"""

import os
import time
from typing import Dict, List, Tuple
import json
import google.generativeai as genai
from document_indexer import DocumentIndexer
from config import (
    LLM_MODEL, GEMINI_API_KEY, BM25_TOP_K,
    TRACK_COSTS, COST_PER_1K_INPUT_TOKENS, COST_PER_1K_OUTPUT_TOKENS
)


class DocumentQASystem:
    """Main Q&A system combining BM25 retrieval with Gemini answering"""

    def __init__(self):
        self.indexer = DocumentIndexer()
        self.api_key = GEMINI_API_KEY or os.getenv('GEMINI_API_KEY')
        
        # Configure Gemini API
        genai.configure(api_key=self.api_key)
        self.model = genai.GenerativeModel(LLM_MODEL)
        
        self.total_cost = 0.0
        self.total_input_tokens = 0
        self.total_output_tokens = 0
        self.query_count = 0
        self.failed_queries = 0
        
        # Rate limiting for free tier (60 requests/minute typical)
        self.request_delay = 0.1  # 100ms delay between requests (10 requests/sec max, but free tier ~1 req/sec)
        self.last_request_time = 0

    def setup_documents(self, documents: List[Dict]) -> None:
        """Initialize indexer with documents"""
        self.indexer.load_documents(documents)

    def _prepare_context(self, retrieved_chunks: List[Dict]) -> str:
        """Format retrieved chunks into context for LLM"""
        context_parts = []
        for result in retrieved_chunks:
            chunk = result['chunk']
            
            # Build source info from available fields
            source_info = []
            if 'document' in chunk:
                source_info.append(f"Document: {chunk['document']}")
            if 'section' in chunk:
                source_info.append(f"Section: {chunk['section']}")
            if 'title' in chunk:
                source_info.append(f"Title: {chunk['title']}")
            
            source = "[" + " | ".join(source_info) + "]" if source_info else "[Source]"
            context_parts.append(f"{source}\n{chunk['content']}\n")

        return "\n---\n".join(context_parts)

    def _call_gemini(self, system_prompt: str, user_message: str) -> Tuple[str, Dict]:
        """
        Call Gemini API with rate limiting and error handling for free tier.
        
        Returns:
            (response_text, token_usage_dict)
        """
        # Rate limiting for free tier
        elapsed = time.time() - self.last_request_time
        if elapsed < self.request_delay:
            wait_time = self.request_delay - elapsed
            time.sleep(wait_time)
        
        self.last_request_time = time.time()
        
        full_message = f"{system_prompt}\n\n{user_message}"
        
        try:
            response = self.model.generate_content(
                full_message,
                generation_config=genai.types.GenerationConfig(
                    max_output_tokens=500,
                    temperature=0.7,
                )
            )
            
            answer = response.text
            
            # Estimate tokens (Gemini free tier doesn't always return exact counts)
            input_tokens = len(full_message.split()) * 1.3
            output_tokens = len(answer.split()) * 1.3
            
            cost = (input_tokens * COST_PER_1K_INPUT_TOKENS +
                    output_tokens * COST_PER_1K_OUTPUT_TOKENS)
            
            self.total_input_tokens += int(input_tokens)
            self.total_output_tokens += int(output_tokens)
            self.total_cost += cost
            
            return answer, {
                'input_tokens': int(input_tokens),
                'output_tokens': int(output_tokens),
                'cost': cost,
                'success': True
            }
        except Exception as e:
            error_msg = str(e)
            self.failed_queries += 1
            print(f"[API Error] {error_msg}")
            
            return "[Could not generate answer - API Error]", {
                'input_tokens': 0,
                'output_tokens': 0,
                'cost': 0,
                'success': False,
                'error': error_msg
            }

    def answer_question(self, question: str) -> Dict:
        """
        Answer a question using BM25 retrieval + Gemini.
        
        Returns:
            Dict with answer, sources, and metadata
        """
        self.query_count += 1
        
        # Step 1: Retrieve relevant documents
        retrieved = self.indexer.retrieve(question, top_k=BM25_TOP_K)

        if not retrieved:
            return {
                'question': question,
                'answer': 'I could not find relevant information to answer this question.',
                'sources': [],
                'prediction': '',
                'pred_source': '',
                'pred_section': '',
                'answerable': False,
                'token_usage': {'input_tokens': 0, 'output_tokens': 0, 'cost': 0}
            }

        # Step 2: Prepare context
        context = self._prepare_context(retrieved)

        # Step 3: Generate answer with Gemini
        system_prompt = """You are a helpful Q&A assistant for government policy documents. Answer questions based on the provided context.

Instructions:
1. Answer the question directly and accurately based on the context
2. If the answer is in the context, provide it with citations to specific documents
3. If the question cannot be answered from the context, say "I cannot find this information in the provided documents"
4. Always cite which document(s) your answer comes from
5. Be concise and factual"""

        user_message = f"""Context:
{context}

Question: {question}

Please answer the question above based on the provided context. Include the source document name and section."""

        answer_text, token_usage = self._call_gemini(system_prompt, user_message)

        # Step 4: Extract answer and sources
        answerable = "cannot find" not in answer_text.lower()
        sources = []
        pred_source = ""
        pred_section = ""
        
        for result in retrieved:
            chunk = result['chunk']
            doc_name = chunk.get('document', 'Unknown')
            section = chunk.get('section', '')
            
            if doc_name and doc_name not in sources:
                sources.append(doc_name)
                if not pred_source:
                    pred_source = doc_name
                if not pred_section and section:
                    pred_section = section

        return {
            'question': question,
            'answer': answer_text,
            'sources': sources,
            'bm25_scores': [r['score'] for r in retrieved],
            'prediction': answer_text,  # For CSV output format
            'pred_source': pred_source,  # For CSV output format
            'pred_section': pred_section,  # For CSV output format
            'answerable': answerable,
            'token_usage': token_usage
        }

    def get_cost_summary(self) -> Dict:
        """Get cost tracking summary"""
        return {
            'total_cost': round(self.total_cost, 6),
            'total_input_tokens': int(self.total_input_tokens),
            'total_output_tokens': int(self.total_output_tokens),
            'total_queries': self.query_count,
            'successful_queries': self.query_count - self.failed_queries,
            'failed_queries': self.failed_queries,
            'avg_cost_per_query': round(self.total_cost / max(1, self.query_count - self.failed_queries), 6) if (self.query_count - self.failed_queries) > 0 else 0
        }
