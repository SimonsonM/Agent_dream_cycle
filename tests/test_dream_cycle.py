"""Core helpers in dream_cycle.py: UCB1 scoring, relevance pre-filter, arXiv parsing."""

import math
import unittest
from unittest.mock import MagicMock, patch

from dream_cycle import AGENT_PROFILES, fetch_arxiv, keyword_score, top_k_items, ucb1_score

ATOM = """<?xml version="1.0"?>
<feed xmlns="http://www.w3.org/2005/Atom">
  <entry>
    <id>http://arxiv.org/abs/2601.00001v1</id>
    <title> Self-Improving Agents </title>
    <summary> We study agents that improve overnight. </summary>
    <author><name>A. Author</name></author>
  </entry>
</feed>"""


class TestUCB1(unittest.TestCase):
    def test_unvisited_is_infinite(self):
        self.assertEqual(ucb1_score(0, 0.0, 10, 1.4), float("inf"))

    def test_formula(self):
        expected = 0.5 + 1.4 * math.sqrt(math.log(100) / 10)
        self.assertAlmostEqual(ucb1_score(10, 5.0, 100, 1.4), expected)

    def test_exploration_bonus_shrinks_with_visits(self):
        self.assertGreater(ucb1_score(2, 1.0, 100, 1.4), ucb1_score(50, 25.0, 100, 1.4))


class TestRelevance(unittest.TestCase):
    def test_keyword_score_counts_track_words(self):
        item = {"title": "Retrieval augmented generation", "summary": "graph retrieval"}
        self.assertEqual(keyword_score(item, ["Retrieval & Memory"]), 1)

    def test_top_k_keeps_best(self):
        items = [{"title": "cooking"}, {"title": "agent memory retrieval"}, {"title": "sports"}]
        with patch("dream_cycle.log"):
            kept = top_k_items(items, ["agent memory"], k=1)
        self.assertEqual(kept[0]["title"], "agent memory retrieval")

    def test_top_k_passthrough_when_small(self):
        items = [{"title": "x"}]
        self.assertIs(top_k_items(items, ["y"], k=5), items)


class TestArxiv(unittest.TestCase):
    @patch("dream_cycle.requests.get")
    def test_parses_entries(self, get):
        get.return_value = MagicMock(text=ATOM)
        papers = fetch_arxiv("cat:cs.AI", 1)
        self.assertEqual(len(papers), 1)
        self.assertEqual(papers[0]["title"], "Self-Improving Agents")
        self.assertEqual(papers[0]["arxiv_id"], "2601.00001v1")
        self.assertEqual(papers[0]["authors"], ["A. Author"])

    @patch("dream_cycle.log")
    @patch("dream_cycle.requests.get", side_effect=OSError("offline"))
    def test_network_error_returns_empty(self, _get, _log):
        self.assertEqual(fetch_arxiv("cat:cs.AI"), [])


class TestProfiles(unittest.TestCase):
    def test_profiles_have_queries(self):
        self.assertTrue(AGENT_PROFILES)
        for name, profile in AGENT_PROFILES.items():
            self.assertTrue(profile.get("arxiv_queries"), name)


if __name__ == "__main__":
    unittest.main()
