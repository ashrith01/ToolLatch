import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np

from toollatch.catalog import build_index, load_catalog, load_index, parse_catalog, save_index
from toollatch.encoder import DIMENSIONS
from toollatch.retrieval import coverage, fuse, split_asks, top


class FakeEncoder:
    def __call__(self, texts):
        vectors = np.zeros((len(texts), DIMENSIONS), dtype=np.float32)
        vectors[:, 0] = 1
        return vectors

    documents = __call__


class RetrievalTests(unittest.TestCase):
    def test_clauses_keep_a_quoted_phrase_together(self):
        self.assertEqual(
            split_asks('Find "Orders and Send a gift" and send a summary'),
            ['Find "Orders and Send a gift"', "send a summary"],
        )

    def test_fusion_breaks_ties_by_catalog_order(self):
        self.assertEqual(fuse([2, 1], [1, 2]), [1, 2])
        self.assertEqual(top(np.array([1., 1., 1., 0.]), 2, positive=True), [0, 1])

    def test_selection_reduces_weight_on_the_covered_clause(self):
        similarity = np.array([[1., .9, 0., .1], [0., .1, 1., .9]], dtype=np.float32)
        self.assertEqual(coverage([0, 1, 2, 3], similarity), [0, 2, 1, 3])
        self.assertEqual(coverage([0, 1], None), [0, 1])

    def test_index_round_trip_preserves_shortlist(self):
        encoder = FakeEncoder()
        index = build_index(load_catalog(), encoder)
        request = "Find the open issue and send a summary"
        expected = index.search(request, encoder)
        self.assertEqual(len({tool["id"] for tool in expected["tools"]}), 10)
        with TemporaryDirectory() as folder:
            path = Path(folder) / "index"
            save_index(index, path)
            if os.name == "posix":
                self.assertEqual(path.stat().st_mode & 0o077, 0)
            self.assertEqual(load_index(path).search(request, encoder), expected)
            with self.assertRaises(FileExistsError):
                save_index(index, path)

    def test_rejects_duplicate_ids(self):
        tool = {"id": "issues.read", "definition": {"name": "Read an issue"}}
        with self.assertRaises(ValueError):
            parse_catalog([tool, tool])
