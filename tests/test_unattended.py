"""Runs started by cron have no terminal. These cover the paths that used to hang or crash."""
import io
import sys
from unittest import mock

import dream_cycle


class NoTTY(io.StringIO):
    def isatty(self):
        return False


def test_model_selection_without_terminal_prefers_qwen(monkeypatch):
    monkeypatch.setattr(sys, "stdin", NoTTY(""))
    monkeypatch.setattr(dream_cycle, "list_ollama_models", lambda: ["llama3.2", "qwen2.5:14b"])
    assert dream_cycle.select_local_model() == "qwen2.5:14b"


def test_model_selection_without_terminal_or_models_uses_default(monkeypatch):
    monkeypatch.setattr(sys, "stdin", NoTTY(""))
    monkeypatch.setattr(dream_cycle, "list_ollama_models", lambda: [])
    assert dream_cycle.select_local_model() == "qwen2.5:7b"


def test_configure_agent_without_terminal_keeps_defaults(monkeypatch):
    monkeypatch.setattr(sys, "stdin", NoTTY(""))
    profile = {"name": "Test", "tracks": ["x"], "default_github_repos": ["a/b", "c/d"]}
    assert dream_cycle.configure_agent("test", profile) == {"github_repos": ["a/b", "c/d"]}


FEED = """<feed xmlns="http://www.w3.org/2005/Atom">
<entry><id>http://arxiv.org/abs/1</id><title>Good</title><summary>ok</summary>
<author><name>A</name></author></entry>
<entry><id>http://arxiv.org/abs/2</id><summary>no title</summary></entry>
</feed>"""


def test_arxiv_skips_malformed_entry_instead_of_dropping_batch():
    response = mock.Mock(text=FEED)
    response.raise_for_status = mock.Mock()
    with mock.patch.object(dream_cycle.requests, "get", return_value=response):
        results = dream_cycle.fetch_arxiv("cat:cs.AI")
    assert [r["title"] for r in results] == ["Good"]
