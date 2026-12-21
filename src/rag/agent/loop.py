"""Pętla agenta: (startowy retrieval), wywołania narzędzi i odpowiedź końcowa jak w RAG.

1. `assisted`: retrieval pytaniem jak w RAG; `autonomous`: samo pytanie.
2. Model dostaje narzędzia swojego trybu. Jeśli zwrócił `tool_calls` → wykonaj narzędzia,
   dopisz wyniki jako wiadomości `role="tool"` i zapytaj ponownie (limit rund z `Settings`).
   Jeśli odpowiedział tekstem → koniec zbierania fragmentów.
3. Odpowiedź końcowa: osobne wywołanie, takie samo jak w zwykłym RAG (`generate.build_messages`
   z niezmienionym promptem + structured output `Answer`), z wszystkimi zebranymi fragmentami.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from typing import Any

from openai import OpenAI

from rag.agent import assisted, autonomous
from rag.agent.state import AgentResult, AgentStep, SeenFragments
from rag.agent.tools import ToolContext, call_tool
from rag.config import Settings
from rag.generation.generate import Answer, build_messages
from rag.generation.llm import chat_kwargs, llm_client
from rag.generation.structured import complete_structured
from rag.retrieval.retrieve import retrieve

# Limity pętli (rundy, fragmenty, k, tokeny) są w `Settings` (`AGENT_*` w `.env`).


def run_agent(
    question: str,
    settings: Settings,
    max_rounds: int | None = None,
    on_step: Callable[[AgentStep], None] | None = None,
    client: OpenAI | None = None,
    collection: str | None = None,
) -> AgentResult:
    """Uruchamia agenta (retrieval, pętla narzędzi, odpowiedź końcowa); kroki przekazuje do `on_step`.

    Tryb z `AGENT_MODE`: `assisted` (startowy retrieval jak w RAG) albo `autonomous` (bez niego).
    """
    client = client or llm_client(settings)
    is_autonomous = settings.agent_mode == "autonomous"
    default_rounds = (
        settings.agent_autonomous_max_rounds if is_autonomous else settings.agent_max_rounds
    )
    max_rounds = max_rounds or default_rounds
    seen = SeenFragments(settings.agent_max_fragments)
    ctx = ToolContext(settings, seen, collection)
    steps: list[AgentStep] = []
    tool_s = llm_s = 0.0

    def record(step: AgentStep) -> None:
        steps.append(step)
        if on_step:
            on_step(step)

    if is_autonomous:
        # 1'. Bez startowego retrievalu – model sam decyduje, czego i gdzie szukać.
        mode = autonomous
        messages: list[dict[str, Any]] = [
            {"role": "system", "content": autonomous.PROMPT},
            {"role": "user", "content": f"Question: {question}"},
        ]
    else:
        # 1. Startowy retrieval – ten sam co w zwykłym RAG (`generate.answer_question`).
        mode = assisted
        t0 = time.perf_counter()
        hits = retrieve(question, settings, k=settings.top_k, collection=collection)
        numbers, _ = seen.add(hits)
        tool_s = time.perf_counter() - t0
        context = seen.format(numbers) if numbers else "No fragments found."
        start = {"name": "search_docs", "query": question, "auto": True}
        record(AgentStep("tool_call", context, start, numbers))
        messages = [
            {"role": "system", "content": assisted.PROMPT},
            {"role": "user", "content": f"Question: {question}\n\nFragments:\n{context}"},
        ]

    # 2. Pętla narzędzi.
    for _ in range(max_rounds):
        t0 = time.perf_counter()
        response = client.chat.completions.create(
            **chat_kwargs(settings),
            messages=messages,
            tools=mode.TOOLS,
            max_tokens=settings.agent_loop_max_tokens,
        )
        llm_s += time.perf_counter() - t0
        message = response.choices[0].message

        if not message.tool_calls:  # brak wywołań narzędzi → koniec zbierania fragmentów
            record(AgentStep("done", message.content or ""))
            break

        # Odpowiedź asystenta z tool_calls musi trafić do historii PRZED wynikami narzędzi.
        messages.append(message.model_dump(exclude_none=True))
        for call in message.tool_calls:
            t0 = time.perf_counter()
            step = call_tool(
                ctx, mode.SPECS, call.function.name, call.function.arguments, mode.EXAMPLES
            )
            tool_s += time.perf_counter() - t0
            record(step)
            messages.append({"role": "tool", "tool_call_id": call.id, "content": step.content})
    else:
        record(AgentStep("done", f"limit rund ({max_rounds})"))

    # 3. Odpowiedź końcowa – jak w zwykłym RAG, numeracja fragmentów jak w wynikach narzędzi.
    t0 = time.perf_counter()
    answer, output_mode = complete_structured(
        client, settings, build_messages(question, seen.hits), Answer
    )
    llm_s += time.perf_counter() - t0
    return AgentResult(
        question, answer, seen.hits, output_mode, round(tool_s, 2), round(llm_s, 2), steps=steps
    )
