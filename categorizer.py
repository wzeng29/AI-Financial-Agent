import os
import re
from concurrent.futures import ThreadPoolExecutor
from difflib import SequenceMatcher
from pathlib import Path
from threading import Lock

import pandas as pd
from openai import OpenAI

from config import (
    CATEGORY_CACHE_CSV,
    EXPENSES_CSV,
    EXPENSE_CATEGORIES,
    MAX_WORKERS,
    OPENAI_MODEL,
    RAG_AUTO_MATCH_THRESHOLD,
    RAG_TOP_K,
)


_openai_client = None
_category_cache = None
_cache_lock = Lock()


def get_openai_client():
    global _openai_client

    if _openai_client is not None:
        return _openai_client

    if not os.getenv("OPENAI_API_KEY"):
        return None

    _openai_client = OpenAI()
    return _openai_client


def load_category_cache(cache_csv=CATEGORY_CACHE_CSV):
    global _category_cache

    if _category_cache is not None:
        return _category_cache

    cache = {}
    cache_path = Path(cache_csv)

    if cache_path.exists():
        cached_df = pd.read_csv(cache_path)
        for _, row in cached_df.iterrows():
            description = str(row.get("Description", "")).strip().lower()
            category = str(row.get("Category", "")).strip()
            if description and category:
                cache[description] = category

    _category_cache = cache
    return _category_cache


def save_category_cache(cache_csv=CATEGORY_CACHE_CSV):
    cache = load_category_cache(cache_csv)
    cache_rows = [
        {"Description": description, "Category": category}
        for description, category in sorted(cache.items())
    ]
    pd.DataFrame(cache_rows, columns=["Description", "Category"]).to_csv(cache_csv, index=False)


def normalize_description(description):
    text = (description or "").lower()
    text = re.sub(r"\b\d+(\.\d+)?\s*(usd|cad|cny|hkd)\b", " ", text)
    text = re.sub(r"@\s*\d+(\.\d+)?", " ", text)
    text = re.sub(r"\b\d+\b", " ", text)
    text = re.sub(r"[^a-z\s*]", " ", text)
    return " ".join(text.split())


def normalize_category(category_text):
    cleaned = (category_text or "").strip()

    for category in EXPENSE_CATEGORIES:
        if cleaned.lower() == category.lower():
            return category

    return None


def build_rag_examples(expenses_csv=EXPENSES_CSV):
    examples = []
    seen = set()
    cache = load_category_cache()

    for description, category in cache.items():
        normalized = normalize_description(description)
        if normalized and category:
            key = (normalized, category)
            if key not in seen:
                examples.append(
                    {
                        "normalized": normalized,
                        "description": description,
                        "category": category,
                    }
                )
                seen.add(key)

    expenses_path = Path(expenses_csv)
    if expenses_path.exists():
        expenses_df = pd.read_csv(expenses_csv)
        for _, row in expenses_df.iterrows():
            category = normalize_category(row.get("Category"))
            description = str(row.get("Description", "")).strip()
            normalized = normalize_description(description)
            if normalized and category:
                key = (normalized, category)
                if key not in seen:
                    examples.append(
                        {
                            "normalized": normalized,
                            "description": description,
                            "category": category,
                        }
                    )
                    seen.add(key)

    return examples


def retrieve_similar_examples(description, top_k=RAG_TOP_K):
    query = normalize_description(description)
    if not query:
        return []

    scored_examples = []
    for example in build_rag_examples():
        score = SequenceMatcher(None, query, example["normalized"]).ratio()
        if score > 0:
            scored_examples.append((score, example))

    scored_examples.sort(key=lambda item: item[0], reverse=True)
    return scored_examples[:top_k]


def choose_rag_category(retrieved_examples):
    if not retrieved_examples:
        return None

    best_score = retrieved_examples[0][0]
    best_examples = [example for score, example in retrieved_examples if score == best_score]

    if best_score >= RAG_AUTO_MATCH_THRESHOLD:
        categories = {example["category"] for example in best_examples}
        if len(categories) == 1:
            return best_examples[0]["category"]

    return None


def categorize_expense(description):
    cache = load_category_cache()
    cache_key = description.strip().lower()

    with _cache_lock:
        if cache_key in cache:
            return cache[cache_key]

    retrieved_examples = retrieve_similar_examples(description)
    rag_category = choose_rag_category(retrieved_examples)
    if rag_category is not None:
        with _cache_lock:
            cache[cache_key] = rag_category
        return rag_category

    client = get_openai_client()

    if client is not None:
        try:
            rag_context = "\n".join(
                f'- Similar example: "{example["description"]}" -> {example["category"]} (similarity {score:.2f})'
                for score, example in retrieved_examples
            )
            prompt = f"""
Instant response needed - You are categorizing a credit card transaction for a personal budget.
Search the web if needed to identify the merchant from the description.
Return exactly one category from this list and nothing else, if not sure return N/A:
{", ".join(EXPENSE_CATEGORIES)}

Transaction description: {description}

Rules:
- Search online for the merchant name and context to choose the best category.
- Reuse the category from a highly similar example when it clearly matches the same merchant or service.

Retrieved examples:
{rag_context or "- No close examples found."}
""".strip()

            response = client.responses.create(
                model=OPENAI_MODEL,
                tools=[
                    {
                        "type": "web_search",
                        "user_location": {
                            "type": "approximate",
                            "country": "CA",
                            "region": "Ontario",
                            "city": "London",
                            "timezone": "America/Toronto",
                        },
                    }
                ],
                tool_choice="auto",
                input=prompt,
            )
            category = normalize_category(response.output_text)
            if category is not None:
                with _cache_lock:
                    cache[cache_key] = category
                return category
        except Exception as e:
            print(f"Error during OpenAI categorization: {e}")

    category = "Shopping"
    with _cache_lock:
        cache[cache_key] = category
    return category


def warm_category_cache(descriptions):
    cache = load_category_cache()
    unique_descriptions = []
    seen = set()

    for description in descriptions:
        cache_key = description.strip().lower()
        if not cache_key or cache_key in seen or cache_key in cache:
            continue
        seen.add(cache_key)
        unique_descriptions.append(description)

    if not unique_descriptions:
        return

    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        list(executor.map(categorize_expense, unique_descriptions))

    save_category_cache()
