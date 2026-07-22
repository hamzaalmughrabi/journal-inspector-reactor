"""
llm/summarizer.py — LangChain-based researcher profile summarizer.

Uses the configured LLM provider (OpenAI / Gemini / Ollama) to generate
a concise, professional summary of a researcher's academic profile.

IMPORTANT: The LLM is ONLY used for text summarization — NOT for any
calculations or scoring logic (those are done deterministically in scoring.py).
"""
from __future__ import annotations

import logging
from typing import Any, Dict, Optional

from researcher_eval.config import settings
from researcher_eval.core.scoring import ScoredResearcher

logger = logging.getLogger(__name__)

# ── LLM Prompt ────────────────────────────────────────────────────────────────
SUMMARY_PROMPT_TEMPLATE = """You are an academic research analyst writing concise evaluation summaries for university administrators.

Generate a professional 3-5 sentence summary for the following researcher profile:

Name: {name}
Department: {department}
Scientific Score: {score}/100 (Category: {category}, Rank #{rank})
H-Index: {h_index}
Total Citations: {total_citations}
Total Publications: {total_publications}
Q1 Journal Publications: {q1_count}
Q2 Journal Publications: {q2_count}
Q1/Q2 Ratio: {q1q2_pct:.0f}%
Co-authors: {coauthor_count}
Productivity Trend (slope): {trend:+.2f} publications/year

Instructions:
- Be factual and data-driven
- Highlight strengths and areas for improvement
- Keep the tone formal and analytical
- Do NOT invent data not provided above
- Write in English
"""


# ── LLM Client (cached per-process) ──────────────────────────────────────────
_llm_instance = None


def _get_llm():
    global _llm_instance
    if _llm_instance is not None:
        return _llm_instance

    if not settings.llm_enabled:
        raise RuntimeError("LLM is disabled in config (LLM_ENABLED=false)")

    provider = settings.llm_provider.lower()

    if provider == "openai":
        from langchain_openai import ChatOpenAI
        _llm_instance = ChatOpenAI(
            model=settings.llm_model,
            api_key=settings.openai_api_key,
            max_tokens=settings.llm_max_tokens,
            temperature=settings.llm_temperature,
        )
    elif provider == "gemini":
        from langchain_google_genai import ChatGoogleGenerativeAI
        _llm_instance = ChatGoogleGenerativeAI(
            model=settings.llm_model,
            google_api_key=settings.gemini_api_key,
            max_output_tokens=settings.llm_max_tokens,
            temperature=settings.llm_temperature,
        )
    elif provider == "ollama":
        from langchain_community.chat_models import ChatOllama
        _llm_instance = ChatOllama(
            model=settings.llm_model,
            base_url=settings.ollama_base_url,
            num_predict=settings.llm_max_tokens,
            temperature=settings.llm_temperature,
        )
    else:
        raise ValueError(f"Unsupported LLM provider: {provider}")

    logger.info(f"LLM initialized: {provider} / {settings.llm_model}")
    return _llm_instance


# ── Main function ─────────────────────────────────────────────────────────────
async def generate_researcher_summary(
    metrics: Dict[str, Any],
    scored: ScoredResearcher,
) -> str:
    """
    Generate an LLM-based summary for a researcher.
    
    Args:
        metrics: Raw metrics dict from Agent 2
        scored: ScoredResearcher from Agent 3

    Returns:
        Summary string (or empty string on failure)
    """
    if not settings.llm_enabled:
        return ""

    q1 = metrics.get("q1_count", 0) or 0
    q2 = metrics.get("q2_count", 0) or 0
    pubs = metrics.get("total_publications", 0) or 1
    q1q2_pct = (q1 + q2) / pubs * 100

    prompt = SUMMARY_PROMPT_TEMPLATE.format(
        name=metrics.get("input_name", "Unknown"),
        department=metrics.get("department") or "Not specified",
        score=scored.score,
        category=scored.category,
        rank=scored.rank,
        h_index=metrics.get("h_index", 0) or 0,
        total_citations=metrics.get("total_citations", 0) or 0,
        total_publications=metrics.get("total_publications", 0) or 0,
        q1_count=q1,
        q2_count=q2,
        q1q2_pct=q1q2_pct,
        coauthor_count=metrics.get("coauthor_count", 0) or 0,
        trend=scored.productivity_trend or 0.0,
    )

    try:
        llm = _get_llm()
        from langchain_core.messages import HumanMessage
        response = await llm.ainvoke([HumanMessage(content=prompt)])
        summary = response.content.strip()
        logger.debug(f"LLM summary generated for {metrics.get('input_name')}")
        return summary
    except Exception as e:
        logger.warning(f"LLM call failed: {e}")
        raise  # Let Agent 3 fall back to rule-based


async def generate_batch_summaries(
    researchers_data: list,
) -> Dict[int, str]:
    """
    Generate summaries for multiple researchers.
    Returns {researcher_id: summary_text}
    """
    results = {}
    for item in researchers_data:
        try:
            from researcher_eval.core.scoring import ScoredResearcher
            scored = ScoredResearcher(
                researcher_id=item["researcher_id"],
                score=item["score"],
                rank=item["rank"],
                category=item["category"],
                score_breakdown=item.get("score_breakdown", {}),
                productivity_trend=item.get("productivity_trend", 0.0),
            )
            summary = await generate_researcher_summary(item, scored)
            results[item["researcher_id"]] = summary
        except Exception as e:
            logger.warning(f"Summary failed for researcher {item.get('researcher_id')}: {e}")
            results[item["researcher_id"]] = ""
    return results
