"""
config.py
---------
Centralized configuration loader.

Loads environment variables from a local ".env" file (never committed to
version control) so that API keys are never hardcoded into source files.
"""

import os
from dotenv import load_dotenv

# Load variables from .env file into the process environment
load_dotenv()

# Centralized configuration values, used throughout the project
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

# Path constants, kept in one place so they're easy to change
DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
SPORTS_FACTS_PATH = os.path.join(DATA_DIR, "sports_facts.json")
CHROMA_DB_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "chroma_db")

if not GEMINI_API_KEY:
    print("[WARNING]: GEMINI_API_KEY is missing. Check your .env file setup!")
