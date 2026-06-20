"""Configuration for Document Q&A System using Gemini"""

# LLM Configuration
LLM_MODEL = "gemini-pro"  # Updated model name for Gemini API
GEMINI_API_KEY = None  # Set via environment variable GEMINI_API_KEY

# Retrieval Configuration
BM25_TOP_K = 3  # Number of top documents to retrieve
MAX_CONTEXT_TOKENS = 8000  # Max tokens for context (Gemini supports more)
MAX_QUESTION_TOKENS = 100

# Cost Tracking
TRACK_COSTS = True
# Gemini pricing (as of 2024)
COST_PER_1K_INPUT_TOKENS = 0.075 / 1000   # $0.075 per 1M input tokens
COST_PER_1K_OUTPUT_TOKENS = 0.30 / 1000   # $0.30 per 1M output tokens

# Document Configuration
CHUNK_SIZE = 400  # Characters per chunk
CHUNK_OVERLAP = 100  # Overlap between chunks
