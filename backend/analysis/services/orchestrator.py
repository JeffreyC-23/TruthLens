# analysis/services/orchestrator.py — Routes analysis requests to one or more agents.
#
# This is the single entry point that views.py calls. The view doesn't know or care
# which agent runs — it just calls run_analysis() and gets a result back.
# That separation means we can swap from single-agent to multi-agent without
# touching any view or URL code.
#
# MVP:    run_analysis() calls only the GPT agent.
# Future: run_parallel_analysis() fans out to all agents concurrently,
#         then aggregate() combines their results into a final verdict.

from .gpt_agent import analyze as gpt_analyze


def run_analysis(text: str) -> dict:
    """
    Main entry point for credibility analysis.

    MVP: delegates directly to the GPT agent.
    Multi-agent (future): replace this body with a call to run_parallel_analysis().
    """
    return gpt_analyze(text)


# ---------------------------------------------------------------------------
# Multi-agent scaffold (future — uncomment and complete when ready)
# ---------------------------------------------------------------------------
# from concurrent.futures import ThreadPoolExecutor
# from .claude_agent import analyze as claude_analyze
# from .gemini_agent import analyze as gemini_analyze
#
# AGENTS = [gpt_analyze, claude_analyze, gemini_analyze]
#
# def run_parallel_analysis(text: str) -> dict:
#     # ThreadPoolExecutor runs each agent's analyze() function in its own thread,
#     # all at the same time. Total time ≈ slowest single agent (not sum of all).
#     with ThreadPoolExecutor() as pool:
#         results = list(pool.map(lambda fn: fn(text), AGENTS))
#     return aggregate(results)
#
# def aggregate(results: list) -> dict:
#     """
#     Combine results from multiple agents into a single final verdict.
#     Logic: normalize labels, compute consensus stress score,
#     merge suspicious claims, and flag disagreement as uncertainty.
#     """
#     pass
