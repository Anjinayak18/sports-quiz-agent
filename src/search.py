"""
search.py
---------
Handles live web search via DuckDuckGo (no API key required).

This module should be the ONLY place in the codebase that talks to the
search backend directly, so it's easy to swap providers later if needed.
"""

from duckduckgo_search import DDGS
from duckduckgo_search.exceptions import DuckDuckGoSearchException


def get_live_news_context(sport_name, max_results=3):
    """
    Searches the live web for recent sport news, matches, or events.
    Returns a unified text summary of the top search snippets.
    """
    search_query = f"{sport_name} latest tournament results championship winners news"
    retrieved_texts = []

    print(f"Executing web search for: '{search_query}'...")
    try:
        with DDGS() as ddgs:
            results = ddgs.text(search_query, max_results=max_results)

            for index, r in enumerate(results, start=1):
                title = r.get("title", "No Title")
                snippet = r.get("body", "No Snippet Content Available")
                retrieved_texts.append(f"Web Source {index}: {title}\nSnippet: {snippet}")

    except DuckDuckGoSearchException as e:
        print(f"Web Search failed (DuckDuckGo error): {e}")
        return "No recent search engine updates available due to search provider issues."
    except Exception as e:
        print(f"Web Search fell back or failed: {e}")
        return "No recent search engine updates available due to system connectivity."

    if not retrieved_texts:
        return "No recent web results were found for this query."

    return "\n\n".join(retrieved_texts)
