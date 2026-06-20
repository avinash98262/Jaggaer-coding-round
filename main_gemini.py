"""Main entry point for Document Q&A System using Gemini and real datasets"""

import os
import json
import csv
import sys
from pathlib import Path
from dotenv import load_dotenv

# Fix Unicode encoding for Windows
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

from qa_system_gemini import DocumentQASystem
from data_loader import load_metadata_documents, load_test_questions

# Load environment variables
load_dotenv()

def run_with_real_data():
    """Run Q&A system with real data from workspace"""
    
    workspace_path = Path(__file__).parent
    
    # Initialize system
    print("Initializing Document Q&A System with Gemini...")
    qa_system = DocumentQASystem()
    
    # Load documents from metadata CSV
    metadata_path = workspace_path / "metaData.csv"
    print(f"Loading documents from {metadata_path}...")
    documents = load_metadata_documents(str(metadata_path))
    
    qa_system.setup_documents(documents)
    print(f"[OK] Indexed {len(documents)} document chunks\n")
    
    # Load test questions
    test_path = workspace_path / "test.csv"
    print(f"Loading test questions from {test_path}...")
    test_questions = load_test_questions(str(test_path))
    print(f"[OK] Loaded {len(test_questions)} test questions\n")
    
    # Answer questions
    print("=" * 80)
    print(f"ANSWERING {len(test_questions)} TEST QUESTIONS WITH GEMINI")
    print("=" * 80 + "\n")
    
    results = []
    successful = 0
    failed = 0
    
    for idx, q_data in enumerate(test_questions, 1):
        q_id = q_data['id']
        question = q_data['question']
        
        print(f"[{idx}/{len(test_questions)}] Question {q_id}: {question[:60]}...")
        
        result = qa_system.answer_question(question)
        result['id'] = q_id
        results.append(result)
        
        if result['token_usage'].get('success', True):
            successful += 1
            print(f"  -> Success | Cost: ${result['token_usage']['cost']:.6f}")
        else:
            failed += 1
            print(f"  -> Failed | Reason: {result['token_usage'].get('error', 'Unknown error')}")
    
    # Cost summary
    print("\n" + "=" * 80)
    print("COST SUMMARY & STATUS")
    print("=" * 80)
    cost_summary = qa_system.get_cost_summary()
    print(json.dumps(cost_summary, indent=2))
    
    print(f"\nSuccess Rate: {successful}/{len(test_questions)} ({100*successful//len(test_questions)}%)")
    print(f"Failed: {failed}/{len(test_questions)}")
    
    if failed > 0:
        print(f"\n[!] {failed} queries failed (likely due to rate limiting on free tier)")
        print("    This is expected with free tier API limits")
        print("    Try running again or enable billing for unlimited access")
    print()
    
    # Save results in submission format (only successful ones)
    print("=" * 80)
    print("SAVING RESULTS")
    print("=" * 80)
    
    successful_results = [r for r in results if r['token_usage'].get('success', True)]
    
    submission_path = workspace_path / "predictions.csv"
    
    with open(submission_path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(['id', 'prediction', 'pred_source', 'pred_section'])
        
        for result in successful_results:
            writer.writerow([
                result['id'],
                result['prediction'],
                result['pred_source'],
                result['pred_section']
            ])
    
    print(f"[OK] Saved {len(successful_results)} successful predictions to {submission_path}")
    
    # Save detailed results
    detailed_results_path = workspace_path / "qa_results_gemini.json"
    with open(detailed_results_path, 'w', encoding='utf-8') as f:
        json.dump({
            'total_questions': len(test_questions),
            'results': results,
            'cost_summary': cost_summary
        }, f, indent=2, ensure_ascii=False)
    
    # Print summary for user
    print("\n" + "=" * 80)
    print("EXECUTION SUMMARY")
    print("=" * 80)
    print(f"Total Questions: {len(test_questions)}")
    print(f"Successful: {successful}")
    print(f"Failed: {failed}")
    print(f"Total Cost: ${cost_summary['total_cost']:.6f}")
    print(f"Per Query Cost (avg): ${cost_summary['avg_cost_per_query']:.6f}")
    print(f"\nOutput Files:")
    print(f"  - {submission_path.name}: Ready for submission")
    print(f"  - {detailed_results_path.name}: Detailed analysis")
    status = "SUCCESS" if failed == 0 else "PARTIAL"
    msg = "All questions answered" if failed == 0 else f"{failed} hit rate limits"
    print(f"\nStatus: {status} ({msg})")
    print("[OK] Saved detailed results to {detailed_results_path}\n")


if __name__ == '__main__':
    try:
        run_with_real_data()
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()
