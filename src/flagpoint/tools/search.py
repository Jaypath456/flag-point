"""search_code: BM25 ranking of functions by their names and source."""

from __future__ import annotations

import math
import re
from collections import Counter

from pydantic import Field, StrictInt

from flagpoint.index import ProjectIndex
from flagpoint.schemas import Contract, ToolResult
from flagpoint.tools.common import evidence, function_id, line_id

TOOL_NAME = "search_code"
DESCRIPTION = (
    "Search functions and methods (tests included) by words in their names and source. Returns "
    "up to `limit` (1-10, default 5) with full source and the IDs of the matching lines."
)
_BOUNDARIES = (re.compile(r"([A-Z]+)([A-Z][a-z])"), re.compile(r"([a-z0-9])([A-Z])"))
_TOKEN = re.compile(r"[A-Za-z0-9]+")


class SearchCodeArgs(Contract):
    query: str = Field(min_length=2, max_length=200)
    limit: StrictInt = Field(default=5, ge=1, le=10)


def tokenize(text: str) -> list[str]:
    """Split camel case, snake case and dotted names into lowercase terms."""
    for boundary in _BOUNDARIES:
        text = boundary.sub(r"\1 \2", text)
    return [token.lower() for token in _TOKEN.findall(text)]


def _scores(terms: list[str], documents: dict[str, list[str]]) -> dict[str, float]:
    """BM25 (k1 = 1.5, b = 0.75) of every document that contains a term."""
    average = sum(map(len, documents.values())) / max(len(documents), 1)
    counts = {key: Counter(words) for key, words in documents.items()}
    scores = {}
    for term in terms:
        matching = sum(term in c for c in counts.values())
        idf = math.log(1 + (len(documents) - matching + 0.5) / (matching + 0.5))
        for key, count in counts.items():
            if tf := count[term]:
                norm = tf + 1.5 * (0.25 + 0.75 * len(documents[key]) / average)
                scores[key] = scores.get(key, 0.0) + idf * tf * 2.5 / norm
    return scores


def search_code(index: ProjectIndex, args: SearchCodeArgs) -> ToolResult:
    functions = {s.id: s for s in index.symbols.values() if s.kind != "class"}
    lines = {key: index.sources[s.path].splitlines()[s.comment_start - 1 : s.end]
             for key, s in functions.items()}
    documents = {k: tokenize(functions[k].qualname + " " + " ".join(lines[k])) for k in functions}
    terms = tokenize(args.query)
    scores = _scores(terms, documents)
    ranked = sorted(scores, key=lambda key: (-scores[key], key))
    items = []
    for key in ranked[: args.limit]:
        symbol = functions[key]
        matched = [line_id(index, symbol.path, n)
                   for n, line in enumerate(lines[key], symbol.comment_start)
                   if set(terms) & set(tokenize(line))]
        items.append(evidence(index, function_id(index, symbol), "source", symbol.path,
                              symbol.comment_start, symbol.end, matched=matched))
    return ToolResult(tool=TOOL_NAME, ok=True, evidence=items, total_matched=len(ranked),
                      truncated=len(ranked) > len(items))
