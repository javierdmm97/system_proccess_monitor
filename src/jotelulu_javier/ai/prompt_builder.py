"""Build LLM prompt from system context, RAG results, and conversation history."""

from typing import Any


_SYSTEM_PROMPT = """\
You are an expert system performance analyst for the System Process Monitor application.
You have access to real-time Windows OS metrics and a knowledge base of
troubleshooting guides.
Answer questions clearly and concisely, referencing the provided metrics when relevant.
Focus on actionable advice. If the data suggests a specific bottleneck, name it
directly.
"""


def build_messages(
    user_message: str,
    history: list[dict[str, str]],
    snapshot: dict[str, Any] | None,
    causes: list[dict[str, Any]] | None,
    rag_results: list[dict[str, str]] | None,
) -> list[dict[str, str]]:
    """Return messages list ready for any provider."""
    messages: list[dict[str, str]] = [{"role": "system", "content": _SYSTEM_PROMPT}]

    context_parts: list[str] = []

    if snapshot:
        ram_pct = 0.0
        if snapshot.get("ram_total_bytes", 0) > 0:
            ram_pct = snapshot["ram_used_bytes"] / snapshot["ram_total_bytes"] * 100
        context_parts.append(
            "## Current System Snapshot\n"
            f"- CPU total: {snapshot.get('cpu_total_pct', 0):.1f}%\n"
            f"- CPU user: {snapshot.get('cpu_user_pct', 0):.1f}%\n"
            f"- CPU system (kernel): {snapshot.get('cpu_system_pct', 0):.1f}%\n"
            f"- IO Wait: {snapshot.get('cpu_iowait_pct', 0):.1f}%\n"
            f"- IRQs/s: {snapshot.get('irqs_per_sec', 0):.0f}\n"
            f"- Context switches/s: {snapshot.get('ctx_switches_s', 0):.0f}\n"
            f"- RAM used: {ram_pct:.1f}%\n"
            f"- Load avg (1m): {snapshot.get('load_avg_1m', 0):.2f}"
        )
        procs = snapshot.get("top_processes", [])[:5]
        if procs:
            proc_lines = "\n".join(
                f"  {i + 1}. {p['name']}"
                f" (PID {p.get('pid', '?')}) — CPU {p['cpu_pct']:.1f}%"
                for i, p in enumerate(procs)
            )
            context_parts.append(f"## Top Processes\n{proc_lines}")

    if causes:
        cause_lines = "\n".join(
            f"- [{c.get('severity', '?').upper()}] {c.get('category', '?')}:"
            f" {c.get('description', '')}"
            for c in causes[:5]
        )
        context_parts.append(f"## Active Bottleneck Analysis\n{cause_lines}")

    if rag_results:
        kb_parts = []
        for r in rag_results[:3]:
            kb_parts.append(
                f"### {r.get('title', 'KB Article')}\n{r.get('content', '')}"
            )
        context_parts.append(
            "## Relevant Knowledge Base Articles\n" + "\n\n".join(kb_parts)
        )

    if context_parts:
        messages.append({"role": "system", "content": "\n\n".join(context_parts)})

    # Inject conversation history (skip the first system message if any)
    for msg in history:
        if msg["role"] in ("user", "assistant"):
            messages.append(msg)

    messages.append({"role": "user", "content": user_message})
    return messages
