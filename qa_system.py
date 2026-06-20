"""Document Q&A System using LLM with minimal cost"""

import os
from typing import Dict, List, Tuple
import requests
import json
from document_indexer import DocumentIndexer
from config import (
    LLM_MODEL, LLM_API_KEY, BM25_TOP_K, 
    TRACK_COSTS, COST_PER_1K_INPUT_TOKENS, COST_PER_1K_OUTPUT_TOKENS,
    MAX_CONTEXT_TOKENS
)


class DocumentQASystem:
    """Main Q&A system combining BM25 retrieval with LLM answering"""
    
    def __init__(self):
        self.indexer = DocumentIndexer()
        self.api_key = LLM_API_KEY or os.getenv('OPENAI_API_KEY')
        self.total_cost = 0.0
        self.total_input_tokens = 0
        self.total_output_tokens = 0
        
    def setup_documents(self, documents: List[Dict]) -> None:
        """Initialize indexer with documents"""
        self.indexer.load_documents(documents)
    
    def _prepare_context(self, retrieved_chunks: List[Dict]) -> str:
        """Format retrieved chunks into context for LLM"""
        context_parts = []
        for result in retrieved_chunks:
            chunk = result['chunk']
            source = f"[{chunk['title']} - Doc ID: {chunk['doc_id']}]"
            context_parts.append(f"{source}\n{chunk['content']}\n")
        
        return "\n---\n".join(context_parts)
    
    def _call_llm(self, system_prompt: str, user_message: str) -> Tuple[str, Dict]:
        """
        Call OpenAI API with cost tracking.
        
        Returns:
            (response_text, token_usage_dict)
        """
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "model": LLM_MODEL,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_message}
            ],
            "temperature": 0.7,
            "max_tokens": 500
        }
        
        response = requests.post(
            "https://api.openai.com/v1/chat/completions",
            headers=headers,
            json=payload
        )
        
        response.raise_for_status()
        data = response.json()
        
        # Extract answer and token usage
        answer = data['choices'][0]['message']['content']
        usage = data.get('usage', {})
        
        # Track costs
        input_tokens = usage.get('prompt_tokens', 0)
        output_tokens = usage.get('completion_tokens', 0)
        cost = (input_tokens * COST_PER_1K_INPUT_TOKENS + 
                output_tokens * COST_PER_1K_OUTPUT_TOKENS)
        
        self.total_input_tokens += input_tokens
        self.total_output_tokens += output_tokens
        self.total_cost += cost
        
        return answer, {
            'input_tokens': input_tokens,
            'output_tokens': output_tokens,
            'cost': cost
        }
    
    def answer_question(self, question: str) -> Dict:
        """
        Answer a question using BM25 retrieval + LLM.
        
        Returns:
            Dict with answer, sources, and metadata
        """
        # Step 1: Retrieve relevant documents
        retrieved = self.indexer.retrieve(question, top_k=BM25_TOP_K)
        
        if not retrieved:
            return {
                'question': question,
                'answer': 'I could not find relevant information to answer this question.',
                'sources': [],
                'answerable': False,
                'token_usage': {'input_tokens': 0, 'output_tokens': 0, 'cost': 0}
            }
        
        # Step 2: Prepare context
        context = self._prepare_context(retrieved)
        
        # Step 3: Generate answer with LLM
        system_prompt = """You are a helpful Q&A assistant. Answer questions based on the provided context.
        
Instructions:
1. Answer the question directly and accurately based on the context
2. If the answer is in the context, provide it with citations to specific documents
3. If the question cannot be answered from the context, say "I cannot find this information in the provided documents"
4. Always cite which document(s) your answer comes from

Format your response as:
ANSWER: [Your answer here]
SOURCES: [List of document sources]
"""
        
        user_message = f"""Context:
{context}

Question: {question}

Please answer the question above based on the provided context."""
        
        try:
            answer_text, token_usage = self._call_llm(system_prompt, user_message)
        except Exception as e:
            return {
                'question': question,
                'answer': f'Error calling LLM: {str(e)}',
                'sources': [],
                'answerable': False,
                'token_usage': {'input_tokens': 0, 'output_tokens': 0, 'cost': 0}
            }
        
        # Step 4: Extract answer and sources
        answerable = "cannot find" not in answer_text.lower()
        sources = [f"{r['chunk']['title']} (Doc: {r['chunk']['doc_id']})" 
                   for r in retrieved]
        
        return {
            'question': question,
            'answer': answer_text,
            'sources': sources,
            'bm25_scores': [r['score'] for r in retrieved],
            'answerable': answerable,
            'token_usage': token_usage
        }
    
    def get_cost_summary(self) -> Dict:
        """Get cost tracking summary"""
        return {
            'total_cost': round(self.total_cost, 6),
            'total_input_tokens': self.total_input_tokens,
            'total_output_tokens': self.total_output_tokens,
            'avg_cost_per_query': round(self.total_cost / max(1, self.query_count), 6) if hasattr(self, 'query_count') else 0
        }
