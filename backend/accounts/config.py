# config.py
import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Shared Ollama Cloud API key
OLLAMA_API_KEY = os.getenv("OLLAMA_API_KEY")

if not OLLAMA_API_KEY:
    raise ValueError("⚠️ Missing OLLAMA_API_KEY in .env file.")
