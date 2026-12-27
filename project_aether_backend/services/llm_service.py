"""Placeholder local LLM / RAG integration for AETHER Copilot."""
from typing import Any


def answer_query(question: str, context: dict[str, Any]) -> dict[str, Any]:
    """Generate a Copilot answer from operator question and live DB context.

    Replace this placeholder with Ollama (Llama 3) + FAISS/RAG pipeline calls.
    """
    alerts = context.get("alerts", [])
    predictions = context.get("predictions", [])
    autonomy = context.get("autonomy", {})
    sources = ["Latest telemetry window", "Per-link prediction summary", "Local topology database"]

    top_pred = max(predictions, key=lambda p: p.get("p15", 0.0), default=None)
    top_alert = alerts[0] if alerts else None

    if top_alert:
        answer = (
            f"[Placeholder Copilot] Active alert {top_alert['id']} ({top_alert['anomaly_type']}, "
            f"{top_alert['severity']}) is open on {top_alert['link_id']} with anomaly score "
            f"{top_alert['anomaly_score']:.2f}. Current mode is {autonomy.get('mode', 'RECOMMEND_ONLY')}. "
            "Connect Ollama/Llama 3 in services/llm_service.py for full natural-language diagnosis."
        )
        acp_id = top_alert["id"]
    elif top_pred:
        answer = (
            f"[Placeholder Copilot] No active alerts are open. Highest 15-minute risk link is "
            f"{top_pred['link_id']} ({top_pred['p15'] * 100:.0f}% risk, class '{top_pred['fault_class']}'). "
            f"Autonomy mode is {autonomy.get('mode', 'RECOMMEND_ONLY')}. "
            "Connect Ollama/Llama 3 in services/llm_service.py for full natural-language diagnosis."
        )
        acp_id = None
    else:
        answer = (
            "[Placeholder Copilot] No telemetry or prediction records were found yet. "
            "Connect Ollama/Llama 3 in services/llm_service.py for live offline explanations."
        )
        acp_id = None

    return {
        "answer": answer,
        "sources": sources,
        "acp_id": acp_id,
        "confidence_note": "Placeholder response generated from SQLite context (LLM not yet connected).",
    }
