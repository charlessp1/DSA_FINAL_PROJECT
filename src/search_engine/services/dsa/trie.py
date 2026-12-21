from __future__ import annotations

from search_engine.services.dsa.hash_table import CustomHashMap
from search_engine.services.dsa.heap import BinaryHeap


class TrieNode:
    __slots__ = ("children", "word", "frequency", "subtree_max_freq")

    def __init__(self) -> None:
        self.children: CustomHashMap[str, TrieNode] = CustomHashMap(initial_capacity=17)
        self.word: str | None = None
        self.frequency: int = 0
        self.subtree_max_freq: int = 0


class PrefixTrie:
    def __init__(self) -> None:
        self._root = TrieNode()
        self._word_count = 0
        self._node_count = 1

    @property
    def word_count(self) -> int:
        return self._word_count

    @property
    def node_count(self) -> int:
        return self._node_count

    def __len__(self) -> int:
        return self._word_count

    def __contains__(self, word: str) -> bool:
        return self.exact_frequency(word) > 0

    def insert(self, word: str, count: int = 1) -> None:
        if not word or count <= 0:
            return
        normalized = word.lower()
        node = self._root
        path: list[TrieNode] = [node]

        for ch in normalized:
            nxt = node.children.get(ch)
            if nxt is None:
                nxt = TrieNode()
                node.children[ch] = nxt
                self._node_count += 1
            node = nxt
            path.append(node)

        if node.word is None:
            node.word = normalized
            self._word_count += 1
        node.frequency += count

        term_freq = node.frequency
        for ancestor in path:
            if term_freq > ancestor.subtree_max_freq:
                ancestor.subtree_max_freq = term_freq

    def exact_frequency(self, word: str) -> int:
        if not word:
            return 0
        node = self._find_node(word.lower())
        if node is None or node.word is None:
            return 0
        return node.frequency

    def has_prefix(self, prefix: str) -> bool:
        if not prefix:
            return self._word_count > 0
        return self._find_node(prefix.lower()) is not None

    def _find_node(self, prefix: str) -> TrieNode | None:
        node = self._root
        for ch in prefix:
            nxt = node.children.get(ch)
            if nxt is None:
                return None
            node = nxt
        return node

    def suggest(self, prefix: str, limit: int = 8) -> list[tuple[str, int]]:
        if limit <= 0:
            return []
        normalized = prefix.strip().lower()
        if not normalized:
            return []

        start_node = self._find_node(normalized)
        if start_node is None:
            return []

        candidates: list[tuple[str, int]] = []
        stack: list[TrieNode] = [start_node]

        while stack:
            curr = stack.pop()
            if curr.word is not None:
                candidates.append((curr.word, curr.frequency))
            for _, child in curr.children.items():
                stack.append(child)

        return BinaryHeap.top_k_smallest(
            candidates,
            k=limit,
            key=lambda item: (-item[1], item[0]),
        )
