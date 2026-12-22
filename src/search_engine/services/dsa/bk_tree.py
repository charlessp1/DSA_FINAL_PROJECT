from __future__ import annotations

from dataclasses import dataclass

from search_engine.services.dsa.edit_distance import (
    damerau_levenshtein_distance,
    levenshtein_distance,
)
from search_engine.services.dsa.hash_table import CustomHashMap
from search_engine.services.dsa.heap import BinaryHeap


@dataclass(frozen=True, slots=True)
class BKMatch:
    word: str
    edit_distance: int
    damerau_distance: int
    frequency: int


@dataclass(frozen=True, slots=True)
class BKQueryResult:
    matches: list[BKMatch]
    nodes_visited: int
    total_nodes: int


class _BKNode:
    __slots__ = ("word", "frequency", "children")

    def __init__(self, word: str, frequency: int) -> None:
        self.word = word
        self.frequency = frequency
        self.children: CustomHashMap[int, _BKNode] | None = None


class BKTree:
    def __init__(self) -> None:
        self._root: _BKNode | None = None
        self._size: int = 0

    def __len__(self) -> int:
        return self._size

    def insert(self, word: str, frequency: int = 1) -> None:
        if not word:
            return
        normalized = word.lower()
        if self._root is None:
            self._root = _BKNode(normalized, frequency)
            self._size = 1
            return

        curr = self._root
        while True:
            dist = levenshtein_distance(normalized, curr.word)
            if dist == 0:
                curr.frequency += frequency
                return
            if curr.children is None:
                curr.children = CustomHashMap(initial_capacity=5)
                curr.children[dist] = _BKNode(normalized, frequency)
                self._size += 1
                return
            child = curr.children.get(dist)
            if child is None:
                curr.children[dist] = _BKNode(normalized, frequency)
                self._size += 1
                return
            curr = child

    def search(
        self,
        query: str,
        max_distance: int = 2,
        limit: int = 5,
    ) -> BKQueryResult:
        normalized = query.strip().lower()
        if not normalized or self._root is None or max_distance < 0:
            return BKQueryResult(matches=[], nodes_visited=0, total_nodes=self._size)

        candidates: list[BKMatch] = []
        stack: list[_BKNode] = [self._root]
        visited = 0
        q_first = normalized[0]
        q_len = len(normalized)

        while stack:
            node = stack.pop()
            visited += 1

            d0 = levenshtein_distance(normalized, node.word)
            if d0 <= max_distance:
                dam = damerau_levenshtein_distance(normalized, node.word)
                candidates.append(
                    BKMatch(
                        word=node.word,
                        edit_distance=d0,
                        damerau_distance=dam,
                        frequency=node.frequency,
                    )
                )

            low = d0 - max_distance
            if low < 1:
                low = 1
            high = d0 + max_distance

            if node.children is not None:
                for edge_dist, child in node.children.items():
                    if low <= edge_dist <= high:
                        stack.append(child)

        ranked = BinaryHeap.top_k_smallest(
            candidates,
            k=limit,
            key=lambda m: (
                m.edit_distance,
                m.damerau_distance,
                0 if (m.word and m.word[0] == q_first) else 1,
                -m.frequency,
                abs(len(m.word) - q_len),
                m.word,
            ),
        )

        return BKQueryResult(
            matches=ranked,
            nodes_visited=visited,
            total_nodes=self._size,
        )
