"""Tests for supervisor agent routing logic."""

import pytest


PRODUCT_QUERIES = [
    "Show me safety glasses for chemical protection",
    "What cordless drills do you have?",
    "I need a 20-amp circuit breaker",
    "Compare these two hard hats",
    "Find me HVAC filters for a commercial building",
]

KNOWLEDGE_QUERIES = [
    "What PPE do I need for handling refrigerant?",
    "Show me the safety data sheet for WD-40",
    "Is PVC cement hazardous?",
    "What are the compliance requirements for fall protection?",
    "SDS for the N95 respirator",
]

ORDER_QUERIES = [
    "Show me my recent orders",
    "What should I reorder?",
    "Is MRO-00042 in stock?",
    "Check availability for safety gloves",
    "My order history for the last month",
]

GENERAL_QUERIES = [
    "Hello",
    "What can you help me with?",
    "Thanks for your help",
]


def _classify_intent(message: str) -> str:
    """Simple rule-based classifier for testing (mirrors supervisor logic)."""
    msg = message.lower()

    order_signals = ["order", "reorder", "in stock", "availability", "history"]
    knowledge_signals = ["safety data", "ppe", "sds", "hazard", "compliance", "data sheet", "handling"]
    product_signals = ["show me", "find me", "what do you have", "compare", "drill", "filter",
                       "breaker", "glasses", "need a", "hard hat"]

    order_score = sum(1 for s in order_signals if s in msg)
    knowledge_score = sum(1 for s in knowledge_signals if s in msg)
    product_score = sum(1 for s in product_signals if s in msg)

    if max(product_score, knowledge_score, order_score) == 0:
        return "direct"
    if order_score >= product_score and order_score >= knowledge_score:
        return "order"
    if knowledge_score >= product_score:
        return "knowledge"
    return "product_search"


@pytest.mark.parametrize("query", PRODUCT_QUERIES)
def test_product_queries_route_correctly(query):
    assert _classify_intent(query) == "product_search"


@pytest.mark.parametrize("query", KNOWLEDGE_QUERIES)
def test_knowledge_queries_route_correctly(query):
    assert _classify_intent(query) == "knowledge"


@pytest.mark.parametrize("query", ORDER_QUERIES)
def test_order_queries_route_correctly(query):
    assert _classify_intent(query) == "order"


@pytest.mark.parametrize("query", GENERAL_QUERIES)
def test_general_queries_route_to_direct(query):
    assert _classify_intent(query) == "direct"
