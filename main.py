"""Main entry point for Document Q&A System"""

import os
import json
from dotenv import load_dotenv
from qa_system import DocumentQASystem
from sample_data import SAMPLE_DOCUMENTS

# Load environment variables
load_dotenv()

def run_example():
    """Run example queries through the system"""
    
    # Initialize system
    print("Initializing Document Q&A System...")
    qa_system = DocumentQASystem()
    
    # Setup documents
    print(f"Loading {len(SAMPLE_DOCUMENTS)} documents...")
    qa_system.setup_documents(SAMPLE_DOCUMENTS)
    
    # Example questions covering different scenarios
    test_questions = [
        # Single document, specific fact
        "What is Python used for?",
        
        # Multiple documents answer
        "Which programming languages run in web browsers?",
        
        # Overview/general question
        "What are the main types of cloud computing services?",
        
        # Needle in haystack
        "What does ES6 stand for?",
        
        # Unanswerable question
        "What is the capital of France?",
    ]
    
    # Answer questions
    print("\n" + "="*70)
    print("ANSWERING QUESTIONS")
    print("="*70 + "\n")
    
    results = []
    for i, question in enumerate(test_questions, 1):
        print(f"Question {i}: {question}")
        print("-" * 70)
        
        result = qa_system.answer_question(question)
        results.append(result)
        
        print(f"Answer: {result['answer']}\n")
        print(f"Sources: {', '.join(result['sources'])}")
        print(f"Answerable: {result['answerable']}")
        print(f"Tokens - Input: {result['token_usage']['input_tokens']}, Output: {result['token_usage']['output_tokens']}")
        print(f"Cost for this query: ${result['token_usage']['cost']:.6f}\n")
        print()
    
    # Cost summary
    print("="*70)
    print("COST SUMMARY")
    print("="*70)
    cost_summary = qa_system.get_cost_summary()
    print(json.dumps(cost_summary, indent=2))
    
    # Save results
    with open('qa_results.json', 'w') as f:
        json.dump({
            'questions': test_questions,
            'results': results,
            'cost_summary': cost_summary
        }, f, indent=2)
    
    print("\nResults saved to qa_results.json")

if __name__ == '__main__':
    run_example()
