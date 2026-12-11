import re
import unicodedata
from collections.abc import Sequence
from math import ceil

from app.database.vector_store import VectorSearchResult
from app.schemas.chat import ChatTurn

LEXICAL_STOP_WORDS = {
    "a",
    "about",
    "and",
    "are",
    "as",
    "at",
    "cet",
    "celle",
    "celui",
    "de",
    "des",
    "do",
    "donner",
    "du",
    "for",
    "from",
    "give",
    "how",
    "in",
    "is",
    "la",
    "le",
    "les",
    "me",
    "of",
    "on",
    "the",
    "to",
    "un",
    "une",
    "what",
    "when",
    "where",
    "which",
    "who",
    "why",
}
CROSS_LANGUAGE_DISTANCE_MARGIN = 0.025
LEXICAL_RERANK_WEIGHT = 0.1
FOLLOW_UP_MARKERS = {
    "again",
    "another",
    "above",
    "cela",
    "ceci",
    "cet",
    "cette",
    "ceux",
    "celles",
    "deuxieme",
    "first",
    "former",
    "it",
    "latter",
    "meme",
    "previous",
    "second",
    "same",
    "that",
    "these",
    "this",
    "those",
    "them",
}


def select_relevant_results(
    query: str,
    candidates: list[VectorSearchResult],
    max_results: int,
) -> list[VectorSearchResult]:
    if max_results <= 0:
        raise ValueError("max_results must be greater than zero.")
    if not candidates:
        return []

    unique_candidates = _remove_exact_duplicates(candidates)
    query_terms = set(_terms(query)) - LEXICAL_STOP_WORDS
    lexical_matches = {
        index: len(query_terms.intersection(_terms(candidate.text)))
        for index, candidate in enumerate(unique_candidates)
    }
    minimum_overlap = max(1, ceil(len(query_terms) * 0.4))
    lexical_matches = {
        index: score
        for index, score in lexical_matches.items()
        if score >= minimum_overlap
    }

    if not lexical_matches:
        return unique_candidates[:1]

    best_lexical_distance = min(
        unique_candidates[index].distance for index in lexical_matches
    )
    eligible_indices = set(lexical_matches)
    eligible_indices.update(
        index
        for index, candidate in enumerate(unique_candidates)
        if abs(candidate.distance - best_lexical_distance)
        <= CROSS_LANGUAGE_DISTANCE_MARGIN
    )

    def fusion_score(index: int) -> float:
        semantic_score = 1 / (index + 1)
        lexical_coverage = lexical_matches.get(index, 0) / len(query_terms)
        return semantic_score + LEXICAL_RERANK_WEIGHT * lexical_coverage

    ranked_indices = sorted(
        eligible_indices,
        key=lambda index: (-fusion_score(index), index),
    )
    return [
        unique_candidates[index]
        for index in ranked_indices[:max_results]
    ]


def is_follow_up_question(question: str) -> bool:
    return bool(set(_terms(question)).intersection(FOLLOW_UP_MARKERS))


def build_retrieval_query(
    question: str,
    history: Sequence[ChatTurn],
) -> str:
    if not history or not is_follow_up_question(question):
        return question

    previous_turns: list[str] = []
    for turn in history[-2:]:
        turn_context = f"Student: {turn.question[:400]}"
        if turn.citations:
            turn_context += f"\nAssistant: {turn.answer[:1000]}"
        previous_turns.append(turn_context)

    return (
        "Recent notebook discussion:\n"
        + "\n".join(previous_turns)
        + f"\nCurrent follow-up: {question}"
    )


def _remove_exact_duplicates(
    candidates: list[VectorSearchResult],
) -> list[VectorSearchResult]:
    unique: list[VectorSearchResult] = []
    seen: set[str] = set()
    for candidate in candidates:
        normalized_text = " ".join(_terms(candidate.text))
        if normalized_text and normalized_text not in seen:
            unique.append(candidate)
            seen.add(normalized_text)
    return unique


def _terms(text: str) -> list[str]:
    decomposed = unicodedata.normalize("NFKD", text.casefold())
    normalized = "".join(
        character
        for character in decomposed
        if not unicodedata.combining(character)
    )
    return re.findall(r"[a-z0-9]+", normalized)
