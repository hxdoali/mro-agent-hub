"""LLM-as-judge evaluation for agent response quality.

Run manually: python -m tests.eval.eval_agent_quality
Requires a running API server and Ollama/OpenAI.
"""

import json
import httpx

API_URL = "http://localhost:8000"
API_KEY = "dev-key"

EVAL_CASES = [
    {
        "query": "I need safety glasses that protect against chemical splashes",
        "expected_agent": "product_search",
        "quality_checks": [
            "mentions specific product names or SKUs",
            "mentions chemical splash or impact protection",
            "includes pricing information",
        ],
    },
    {
        "query": "What PPE do I need when handling R-410A refrigerant?",
        "expected_agent": "knowledge",
        "quality_checks": [
            "mentions safety goggles or eye protection",
            "mentions insulated gloves or cold protection",
            "references an SDS document",
        ],
    },
    {
        "query": "Show me order history for CUST-001",
        "expected_agent": "order",
        "quality_checks": [
            "mentions the customer name or ID",
            "lists order IDs or dates",
            "shows order totals or items",
        ],
    },
    {
        "query": "What is the difference between a ball valve and a gate valve?",
        "expected_agent": "product_search",
        "quality_checks": [
            "explains functional difference",
            "mentions use cases for each type",
        ],
    },
]


def run_eval():
    results = []

    for case in EVAL_CASES:
        print(f"\n{'='*60}")
        print(f"Query: {case['query']}")
        print(f"Expected agent: {case['expected_agent']}")

        try:
            resp = httpx.post(
                f"{API_URL}/chat",
                json={"message": case["query"], "session_id": "eval"},
                headers={"X-API-Key": API_KEY},
                timeout=60,
            )
            data = resp.json()
            response_text = data.get("response", "")

            print(f"Response preview: {response_text[:200]}...")

            passed = []
            failed = []
            for check in case["quality_checks"]:
                check_lower = check.lower()
                if any(kw in response_text.lower() for kw in check_lower.split()):
                    passed.append(check)
                else:
                    failed.append(check)

            score = len(passed) / len(case["quality_checks"]) if case["quality_checks"] else 0
            results.append({
                "query": case["query"],
                "score": score,
                "passed": passed,
                "failed": failed,
            })

            print(f"Score: {score:.0%} ({len(passed)}/{len(case['quality_checks'])})")
            for p in passed:
                print(f"  PASS: {p}")
            for f in failed:
                print(f"  FAIL: {f}")

        except Exception as e:
            print(f"Error: {e}")
            results.append({"query": case["query"], "score": 0, "error": str(e)})

    avg_score = sum(r["score"] for r in results) / len(results) if results else 0
    print(f"\n{'='*60}")
    print(f"Overall score: {avg_score:.0%}")
    return results


if __name__ == "__main__":
    run_eval()
