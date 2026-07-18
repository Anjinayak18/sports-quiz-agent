"""
database.py
-----------
Handles all interaction with ChromaDB: initializing the persistent client,
populating it with offline facts, and querying it for relevant context.

This module should be the ONLY place in the codebase that talks to ChromaDB
directly, so storage details stay isolated from the rest of the app.
"""

import os
import json
import chromadb
from chromadb.utils import embedding_functions

from src.config import SPORTS_FACTS_PATH, CHROMA_DB_PATH

COLLECTION_NAME = "sports_history"


def get_chroma_client():
    """Initializes and returns a persistent ChromaDB client saving to disk."""
    return chromadb.PersistentClient(path=CHROMA_DB_PATH)


def _get_embedding_function():
    """
    Returns the embedding function used to convert text into vectors.
    Uses ChromaDB's default (sentence-transformers based) embedder so no
    external embedding API key is required.
    """
    return embedding_functions.DefaultEmbeddingFunction()


def setup_and_populate_db(json_file_path=None):
    """
    Reads the offline JSON facts, creates a collection, and populates it.
    Safe to call every time the app starts -- it only inserts data once.
    """
    json_file_path = json_file_path or SPORTS_FACTS_PATH
    client = get_chroma_client()
    embedding_fn = _get_embedding_function()

    collection = client.get_or_create_collection(
        name=COLLECTION_NAME,
        embedding_function=embedding_fn
    )

    # Avoid re-inserting facts if the database is already populated
    if collection.count() > 0:
        print(f"Database already populated with {collection.count()} facts.")
        return collection

    if not os.path.exists(json_file_path):
        print(f"Error: Raw fact data file not found at {json_file_path}")
        return collection

    with open(json_file_path, "r") as f:
        facts_list = json.load(f)

    documents = []
    metadata_list = []
    ids = []

    for idx, item in enumerate(facts_list):
        documents.append(item["fact"])
        # Storing metadata allows us to filter queries by sport later
        metadata_list.append({"sport": item["sport"]})
        ids.append(f"fact_{idx}")

    collection.add(
        documents=documents,
        metadatas=metadata_list,
        ids=ids
    )
    print(f"Successfully vectorized and stored {len(documents)} facts.")
    return collection


def query_historic_facts(sport, query_text, n_results=2):
    """
    Queries ChromaDB for historic documents relating to a sport.
    Filters results so only facts tagged with the selected sport are returned.
    """
    client = get_chroma_client()
    embedding_fn = _get_embedding_function()
    collection = client.get_or_create_collection(
        name=COLLECTION_NAME,
        embedding_function=embedding_fn
    )

    if collection.count() == 0:
        return []

    results = collection.query(
        query_texts=[query_text],
        n_results=n_results,
        where={"sport": sport}
    )

    return results.get("documents", [[]])[0]
