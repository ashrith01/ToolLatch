"""BM25, exact cosine search and deterministic clause coverage."""

from dataclasses import dataclass
import re

import numpy as np
from sklearn.feature_extraction.text import CountVectorizer


K = 10
WIDTH = 200
RELEVANCE_DEPTH = 10
BASE_WEIGHT = 0.35
DECAY = 0.5
QUERY_PREFIX = "Instruct: Given a user request, retrieve tools needed to complete it\nQuery: "


def clean(value):
    return " ".join(str(value or "").split())


def arguments(tool):
    names = set()
    for key in ("parameters", "required_parameters", "optional_parameters",
                "doc_arguments", "api_arguments", "additional_required_arguments",
                "optional_arguments", "inputs", "inputSchema"):
        args = tool.get(key)
        if isinstance(args, dict):
            args = args.get("properties", args if key != "inputSchema" else {})
            if isinstance(args, dict):
                args = list(args)
        if isinstance(args, str):
            args = re.findall(r"(?:^|[(,])\s*([a-zA-Z_]\w*)", args)
        if isinstance(args, list):
            for arg in args:
                name = arg.get("name") if isinstance(arg, dict) else arg
                if isinstance(name, str) and clean(name):
                    names.add(clean(name))
    return sorted(names)


def document(tool):
    name = clean(tool.get("name"))
    if not name and not clean(tool.get("description")) and tool.get("func_description"):
        fields = dict(re.findall(r"^(Name|Utility): (.*)$", tool["func_description"], re.M))
        if fields:
            return clean(fields.get("Name")) + "\n" + clean(fields.get("Utility")) + "\n"
    return "\n".join([name, clean(tool.get("description")), " ".join(arguments(tool))])


def tokenizer(vocab=None):
    return CountVectorizer(token_pattern=r"(?u)[^\W_]+", stop_words="english",
                           dtype=np.float64, vocabulary=vocab)


def lexical(texts):
    cv = tokenizer()
    matrix = cv.fit_transform(texts).tocsr()
    n, m = matrix.shape
    lengths = np.asarray(matrix.sum(axis=1)).ravel()
    freq = np.bincount(matrix.indices, minlength=m)
    idf = np.log1p((n-freq+.5)/(freq+.5))
    norm = 1.2 * (.25 + .75*lengths/lengths.mean())
    matrix.data *= 2.2 / (matrix.data + np.repeat(norm, np.diff(matrix.indptr)))
    matrix.data *= idf[matrix.indices]
    return cv, matrix.T.tocsr()


def top(scores, width, positive=False):
    # Catalog order breaks boundary ties even when many tools have equal scores.
    ids = np.flatnonzero(scores > 0) if positive else np.arange(len(scores))
    if len(ids) > width:
        floor = np.partition(scores[ids], -width)[-width]
        ids = ids[scores[ids] >= floor]
    return ids[np.argsort(-scores[ids], kind="stable")[:width]].tolist()


def fuse(*lists):
    scores = {}
    for ranking in lists:
        for rank, idx in enumerate(dict.fromkeys(ranking), 1):
            scores[idx] = scores.get(idx, 0.) + 1/(60+rank)
    return sorted(scores, key=lambda i: (-scores[i], i))


QUOTED = re.compile(r'''"[^"\n]*"|“[^”\n]*”|`[^`\n]*`|(?<!\w)'[^'\n]+'(?!\w)''')
ASK = (
    r"(?:(?:please|also|could you|can you|would you)\s+)*"
    r"(?:(?:i (?:also )?(?:want|need|would like)(?: you)? to|"
    r"(?:i(?:'d|’d) like) to)\s+)?"
    r"(?:add|analyze|book|buy|calculate|check|compare|convert|create|delete|"
    r"determine|download|estimate|explain|fetch|filter|find|get|give|identify|"
    r"list|look up|make|monitor|obtain|provide|recommend|remove|retrieve|"
    r"search|send|share|show|summarize|tell|track|translate|update|verify|"
    r"what|when|where|which|who|how)\b"
)
SEPARATOR = re.compile(
    r"(?:[.!?]\s+|[;\n]+\s*|(?:,\s*|\s+)(?:and(?:\s+(?:then|also))?|"
    r"then|also|as well as)\s+|,\s+)\s*(?:[-*]\s+|\d+[.)]\s+)?(?=" + ASK + r")",
    re.IGNORECASE,
)


def split_asks(text):
    # Mask quoted entities without changing the offsets into the original text.
    masked = QUOTED.sub(lambda match: "_" * len(match[0]), text)
    asks = []
    start = 0
    for boundary in SEPARATOR.finditer(masked):
        part = text[start:boundary.start()].strip(" \t\n,;")
        if len(part.split()) >= 3 and len(text[boundary.end():].split()) >= 3:
            asks.append(part)
            start = boundary.end()
    asks.append(text[start:].strip())
    return list(dict.fromkeys(asks))


def rank_strength(n):
    return 1 / (1 + np.arange(n) / RELEVANCE_DEPTH)


def coverage(pool, similarities):
    if similarities is None:
        return pool[:K]
    # Convert clause cosines to within-clause ranks to put the asks on a common scale.
    ranked = np.argsort(-similarities, axis=1, kind="stable")
    affinities = np.empty_like(similarities)
    np.put_along_axis(affinities, ranked, np.broadcast_to(rank_strength(len(pool)), ranked.shape), axis=1)
    base = BASE_WEIGHT * rank_strength(len(pool))
    weights = np.ones(len(affinities))
    available = np.ones(len(pool), dtype=bool)
    picks = []
    for _ in range(min(K, len(pool))):
        benefit = (weights[:, None] * affinities).max(axis=0)
        score = base + (1 - BASE_WEIGHT) * benefit
        index = int(np.argmax(np.where(available, score, -np.inf)))
        picks.append(pool[index])
        available[index] = False
        weights *= 1 - DECAY * affinities[:, index]
    return picks


@dataclass
class Index:
    ids: list
    tools: list
    tokenizer: CountVectorizer
    bm25: object
    vectors: np.ndarray

    def search(self, request, encode):
        if not request.strip():
            raise ValueError("Enter a non-empty request.")
        words = self.tokenizer.transform([request])
        words.data[:] = 1  # The BM25 query uses each distinct term once.
        bm25 = (words @ self.bm25).toarray()[0]
        query_vector = encode([QUERY_PREFIX + request])[0]
        lexical = top(bm25, WIDTH, positive=True)
        dense = top(self.vectors @ query_vector, WIDTH)
        candidates = fuse(lexical, dense)

        clauses = split_asks(request)
        similarities = None
        if len(clauses) > 1:
            clause_vectors = encode([QUERY_PREFIX + clause for clause in clauses])
            similarities = clause_vectors @ self.vectors[candidates].T
        picks = coverage(candidates, similarities)
        return {
            "request": request,
            "clauses": clauses,
            "candidates": len(candidates),
            "tools": [{"id": self.ids[i], "definition": self.tools[i]} for i in picks],
        }
