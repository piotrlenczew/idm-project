"""Agent z tool callingiem. Pętla agenta jest napisana jawnie, bez frameworka.

Dwa tryby (`AGENT_MODE` w `.env`), wspólna pętla i odpowiedź końcowa:
- `assisted` (`assisted.py`) – startowy retrieval jak w RAG, potem model może dobrać fragmenty
  narzędziami `search_docs(query)` i `read_next(n)`,
- `autonomous` (`autonomous.py`) – bez startowego retrievalu; model sam szuka narzędziami
  `search_docs`, `keyword_search`, `read_source` i `list_sources`.

Moduły:
- `loop.py` – `run_agent`: (startowy retrieval), pętla narzędzi, odpowiedź końcowa jak w RAG
  (`generate.build_messages` + structured output `Answer`) ze wszystkimi zebranymi fragmentami,
- `state.py` – kroki agenta, wynik (`AgentResult`) i zebrane fragmenty z numerami,
- `tools.py` – wykonanie wywołania narzędzia (walidacja argumentów, błędy wracają do modelu).

Fragmenty mają numery globalne w obrębie pytania ([1], [2], … przez wszystkie wywołania; ten sam
chunk zwrócony drugi raz zachowuje numer), a kontekst odpowiedzi końcowej ma te same numery.
Dzięki temu `AgentResult` ma ten sam interfejs co `RagResult` (cytowania → źródła mapuje kod),
a ewaluacja i sędzia traktują agenta tak samo jak zwykły RAG.
"""

from rag.agent.loop import run_agent
from rag.agent.state import AgentResult, AgentStep

__all__ = ["AgentResult", "AgentStep", "run_agent"]
