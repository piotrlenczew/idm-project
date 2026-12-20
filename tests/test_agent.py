"""Pętla agenta na atrapach klienta LLM, retrievalu i structured output (bez sieci)."""

import json
from types import SimpleNamespace

import pytest

from rag import agent
from rag.config import load_settings
from rag.generate import Answer, build_messages
from rag.retrieve import Hit


def _hit(name: str, index: int = 0) -> Hit:
    meta = {"source": f"{name}.md", "chunk_index": index, "source_ids": [f"{name}.md#S"]}
    return Hit(f"text {name}{index}", 1.0, meta, id=f"{name}{index}")


class Message(SimpleNamespace):
    """Wiadomość asystenta z `model_dump` jak w SDK openai."""

    def model_dump(self, exclude_none: bool = False) -> dict:
        return {"role": "assistant", "content": self.content, "tool_calls": "..."}


def _reply(content=None, calls=()):
    tool_calls = [
        SimpleNamespace(id=f"c{i}", function=SimpleNamespace(name=name, arguments=json.dumps(args)))
        for i, (name, args) in enumerate(calls)
    ]
    message = Message(content=content, tool_calls=tool_calls or None)
    return SimpleNamespace(choices=[SimpleNamespace(message=message)])


class FakeClient:
    """Atrapa klienta: kolejne odpowiedzi z listy, zapisuje wysłane wiadomości."""

    def __init__(self, replies):
        self.replies = list(replies)
        self.sent: list[list[dict]] = []
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))

    def _create(self, **kwargs):
        self.sent.append(list(kwargs["messages"]))
        return self.replies.pop(0)


@pytest.fixture
def setup(monkeypatch):
    """Atrapy: retrieval zwraca chunki `<zapytanie>0..k-1`, `read_next` – chunk o indeksie +1."""
    settings = load_settings(env_file=None)
    final: dict = {}

    def fake_retrieve(query, settings, k=None, collection=None):
        return [_hit(query.split()[0], i) for i in range(k)]

    def fake_next(hit, settings, collection=None):
        name = hit.metadata["source"].removesuffix(".md")
        index = hit.metadata["chunk_index"] + 1
        return None if index >= 9 else _hit(name, index)

    def fake_structured(client, settings, messages, schema):
        final["messages"] = messages
        return Answer(answer="ok [1]", citations=[1]), "native"

    monkeypatch.setattr(agent, "retrieve", fake_retrieve)
    monkeypatch.setattr(agent, "next_chunk", fake_next)
    monkeypatch.setattr(agent, "complete_structured", fake_structured)
    return settings, final


def test_done_at_once_gives_the_same_answer_call_as_rag(setup):
    settings, final = setup
    client = FakeClient([_reply("DONE")])
    result = agent.run_agent("git question", settings, client=client)
    seeds = [_hit("git", i) for i in range(settings.top_k)]
    assert final["messages"] == build_messages("git question", seeds)
    assert len(client.sent) == 1
    assert "[1] (git.md)" in client.sent[0][1]["content"]  # model widzi startowe fragmenty
    assert result.tool_calls == []
    assert [s.kind for s in result.steps] == ["tool_call", "done"]


def test_search_adds_new_fragments_and_keeps_numbers_of_repeats(setup):
    settings, _ = setup
    top_k = settings.top_k
    client = FakeClient([_reply(calls=[("search_docs", {"query": "git"})]), _reply("DONE")])
    result = agent.run_agent("git question", settings, client=client)
    # search_docs("git") zwraca git0..git2 – wszystkie już są wśród startowych fragmentów.
    assert result.tool_calls[0].numbers == [1, 2, 3]
    assert "(already shown above)" in result.tool_calls[0].content
    assert len(result.hits) == top_k

    client = FakeClient([_reply(calls=[("search_docs", {"query": "vim"})]), _reply("DONE")])
    result = agent.run_agent("git question", settings, client=client)
    assert result.tool_calls[0].numbers == list(
        range(top_k + 1, top_k + 1 + settings.agent_search_k)
    )
    assert result.hits[top_k].text == "text vim0"
    assert client.sent[1][-1]["role"] == "tool"


def test_read_next_returns_following_chunk(setup):
    settings, final = setup
    client = FakeClient([_reply(calls=[("read_next", {"n": "[2]"})]), _reply("DONE")])
    result = agent.run_agent("git question", settings, client=client)
    # Fragment [2] to git1, następny chunk git2 jest już fragmentem [3].
    assert result.tool_calls[0].numbers == [3]

    client = FakeClient([_reply(calls=[("read_next", {"n": settings.top_k})]), _reply("DONE")])
    result = agent.run_agent("git question", settings, client=client)
    assert result.tool_calls[0].numbers == [settings.top_k + 1]
    assert final["messages"][1]["content"].count("text git") == settings.top_k + 1


@pytest.mark.parametrize(
    ("name", "args", "error"),
    [
        ("read_next", {"n": 99}, "must be the number"),
        ("read_next", {}, "Missing argument: n"),
        ("search_docs", {"query": "x", "k": 3}, "Unknown arguments: k"),
        ("list_sources", {}, "Unknown tool"),
    ],
)
def test_bad_tool_calls_return_error_to_model(setup, name, args, error):
    settings, _ = setup
    client = FakeClient([_reply(calls=[(name, args)]), _reply("DONE")])
    result = agent.run_agent("git question", settings, client=client)
    assert error in result.tool_calls[0].error
    assert client.sent[1][-1]["content"].startswith("Error:")


def test_round_limit_stops_the_loop(setup):
    settings, _ = setup
    replies = [_reply(calls=[("search_docs", {"query": f"q{i}"})]) for i in range(5)]
    client = FakeClient(replies)
    result = agent.run_agent("git question", settings, client=client)
    assert len(client.sent) == settings.agent_max_rounds
    assert result.steps[-1].kind == "done"
    assert "limit" in result.steps[-1].content


def test_fragment_limit_caps_the_context(setup):
    settings, _ = setup
    calls = [("search_docs", {"query": f"q{i}"}) for i in range(5)]
    client = FakeClient([_reply(calls=calls), _reply("DONE")])
    result = agent.run_agent("git question", settings, client=client)
    assert len(result.hits) == settings.agent_max_fragments
    assert "Fragment limit reached" in result.tool_calls[-1].content
