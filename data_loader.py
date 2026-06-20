"""Load and process actual datasets from CSV and PDF files"""

import pandas as pd
import PyPDF2
import os
from typing import List, Dict


def load_metadata_documents(metadata_path: str) -> List[Dict]:
    """Load documents from metadata CSV file"""
    df = pd.read_csv(metadata_path)
    documents = []
    
    for idx, row in df.iterrows():
        doc = {
            'id': row.get('chunk_id', f'chunk_{idx}'),
            'document': row.get('document', 'Unknown'),
            'section': row.get('section', 'General'),
            'topic': row.get('topic', 'Uncategorized'),
            'content': row.get('text', '')
        }
        documents.append(doc)
    
    print(f"Loaded {len(documents)} documents from metadata")
    return documents


def load_test_questions(test_path: str) -> List[Dict]:
    """Load test questions from CSV"""
    df = pd.read_csv(test_path)
    questions = []
    
    for idx, row in df.iterrows():
        q = {
            'id': row.get('id', idx),
            'question': row.get('question', ''),
            'contexts': row.get('contexts', '')  # Pre-provided context if any
        }
        questions.append(q)
    
    print(f"Loaded {len(questions)} test questions")
    return questions


def extract_text_from_pdf(pdf_path: str) -> str:
    """Extract all text from a PDF file"""
    text = []
    try:
        with open(pdf_path, 'rb') as file:
            pdf_reader = PyPDF2.PdfReader(file)
            num_pages = len(pdf_reader.pages)
            
            for page_num in range(num_pages):
                page = pdf_reader.pages[page_num]
                page_text = page.extract_text()
                if page_text:
                    text.append(page_text)
        
        return "\n".join(text)
    except Exception as e:
        print(f"Error reading PDF {pdf_path}: {e}")
        return ""


def load_pdf_documents(workspace_path: str) -> List[Dict]:
    """Load documents from PDF files in workspace"""
    documents = []
    
    # Find all PDF files
    pdf_files = [f for f in os.listdir(workspace_path) if f.endswith('.pdf')]
    
    for pdf_file in pdf_files:
        pdf_path = os.path.join(workspace_path, pdf_file)
        print(f"Loading PDF: {pdf_file}")
        
        text = extract_text_from_pdf(pdf_path)
        
        if text:
            doc = {
                'id': pdf_file.replace('.pdf', ''),
                'title': pdf_file,
                'content': text,
                'source_type': 'pdf'
            }
            documents.append(doc)
    
    return documents
