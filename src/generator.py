"""
generator.py
------------
The RAG "brain" of the app. Combines:
  1. Historical facts retrieved from ChromaDB
  2. Live news snippets retrieved from DuckDuckGo
into a single grounded context, then asks the LLM to generate a quiz
strictly from that context. Uses Gemini's structured JSON output mode so
the response can be parsed reliably instead of relying on fragile
text-format matching.

Uses Google Gemini's free API tier via the current "google-genai" SDK
(the older "google-generativeai" package is deprecated).
"""

import json

from google import genai
from google.genai import types

from src.config import GEMINI_API_KEY
from src.database import query_historic_facts
from src.search import get_live_news_context

MODEL_NAME = "gemini-2.5-flash"  # Fast, free-tier friendly Gemini model

# JSON schema Gemini is instructed to strictly follow for structured output
QUIZ_RESPONSE_SCHEMA = {
    "type": "object",
    "properties": {
        "questions": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "question": {"type": "string"},
                    "options": {
                        "type": "object",
                        "properties": {
                            "A": {"type": "string"},
                            "B": {"type": "string"},
                            "C": {"type": "string"},
                            "D": {"type": "string"},
                        },
                        "required": ["A", "B", "C", "D"],
                    },
                    "correct_answer": {"type": "string", "enum": ["A", "B", "C", "D"]},
                    "explanation": {"type": "string"},
                },
                "required": ["question", "options", "correct_answer", "explanation"],
            },
        }
    },
    "required": ["questions"],
}


def _build_unified_context(sport):
    """Gathers and merges historical + live web context for a given sport."""
    db_query = f"{sport} history cup championships rules records"
    db_matches = query_historic_facts(sport=sport, query_text=db_query, n_results=3)
    db_context = "\n".join(db_matches) if db_matches else "No offline historic data recorded."

    web_context = get_live_news_context(sport)

    unified_context = (
        f"=== HISTORICAL FACTS ===\n{db_context}\n\n"
        f"=== LIVE INTERNET NEWS ===\n{web_context}"
    )
    return unified_context


def _build_prompt(sport, difficulty, unified_context, num_questions):
    system_instruction = (
        "You are an expert sports quiz creator. Your job is to write multiple-choice quizzes "
        "relying strictly on the provided Context. Avoid hallucinations. Do not use facts not "
        "found in the Context below. If facts are scarce, make do with what you have, but keep "
        "all details completely accurate to the context.\n\n"
        f"CONTEXT DETAILS:\n{unified_context}"
    )

    user_prompt = (
        f"Generate exactly {num_questions} unique multiple-choice questions for the sport: {sport}.\n"
        f"Difficulty target: {difficulty}.\n"
        "Each explanation should reference the specific fact from the context it is grounded in."
    )

    return system_instruction, user_prompt


def _parse_quiz_json(raw_text):
    """
    Parses the model's JSON response into a Python list of question dicts.
    Strips markdown code fences defensively in case the model adds them.
    """
    cleaned = raw_text.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.strip("`")
        if cleaned.lower().startswith("json"):
            cleaned = cleaned[4:]
        cleaned = cleaned.strip()

    data = json.loads(cleaned)
    return data.get("questions", [])


def compile_quiz_data(sport, difficulty, num_questions=4):
    """
    Full pipeline:
      1. Retrieve historical facts (ChromaDB) and live news (DuckDuckGo).
      2. Merge into a single grounded context.
      3. Ask Gemini to generate a quiz in strict JSON format.
      4. Parse and return the structured questions plus the raw context
         used, for transparency/auditing in the UI.

    Returns:
        (questions: list[dict], unified_context: str)
    """
    if not GEMINI_API_KEY:
        raise RuntimeError(
            "GEMINI_API_KEY is not set. Add it to your .env file before generating a quiz."
        )

    unified_context = _build_unified_context(sport)
    system_instruction, user_prompt = _build_prompt(sport, difficulty, unified_context, num_questions)

    client = genai.Client(api_key=GEMINI_API_KEY)

    response = client.models.generate_content(
        model=MODEL_NAME,
        contents=user_prompt,
        config=types.GenerateContentConfig(
            system_instruction=system_instruction,
            temperature=0.7,
            response_mime_type="application/json",
            response_schema=QUIZ_RESPONSE_SCHEMA,
        ),
    )

    raw_text = response.text

    try:
        questions = _parse_quiz_json(raw_text)
    except (json.JSONDecodeError, AttributeError) as e:
        raise RuntimeError(
            f"Failed to parse quiz JSON from the model response: {e}\nRaw response:\n{raw_text}"
        )

    if not questions:
        raise RuntimeError("The model returned no questions. Try generating again.")

    return questions, unified_context
